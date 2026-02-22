"""
MVP de sistema de reconhecimento facial usando Face++ (FacePlusPlus).
"""

import json
import mimetypes
import os
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

# Carrega .env do diretório do projeto
_env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(dotenv_path=_env_path)

BASE_URL = "https://api-us.faceplusplus.com/facepp/v3"
MAPPING_FILE = Path(__file__).resolve().parent / "face_token_mapping.json"
DEFAULT_OUTER_ID = "face-recognition-faceset"


class FacePlusPlusID:
    """Classe para gerenciar reconhecimento facial via Face++ API."""

    def __init__(self, outer_id: str = DEFAULT_OUTER_ID):
        """
        Inicializa o cliente Face++.

        Args:
            outer_id: Nome/ID do FaceSet (grupo de faces).
        """
        self.api_key = os.getenv("FACEPLUSPLUS_API_KEY")
        self.api_secret = os.getenv("FACEPLUSPLUS_API_SECRET")
        self.outer_id = outer_id
        self._mapping: dict[str, str] = {}
        self._load_mapping()

    def _load_mapping(self) -> None:
        """Carrega o mapeamento face_token -> person_name do JSON local."""
        if MAPPING_FILE.exists():
            try:
                with open(MAPPING_FILE, encoding="utf-8") as f:
                    self._mapping = json.load(f)
            except (json.JSONDecodeError, OSError):
                self._mapping = {}

    def _save_mapping(self) -> None:
        """Salva o mapeamento no JSON local."""
        try:
            with open(MAPPING_FILE, "w", encoding="utf-8") as f:
                json.dump(self._mapping, f, ensure_ascii=False, indent=2)
        except OSError:
            pass

    def _post(self, endpoint: str, files: dict, data: dict | None = None) -> dict:
        """Faz uma requisição POST multipart para a API Face++."""
        if not self.api_key or not self.api_secret:
            raise ValueError("FACEPLUSPLUS_API_KEY e FACEPLUSPLUS_API_SECRET devem estar no .env")

        url = f"{BASE_URL}/{endpoint}"
        payload = {
            "api_key": (None, self.api_key),
            "api_secret": (None, self.api_secret),
            **files,
        }
        if data:
            for k, v in data.items():
                payload[k] = (None, str(v))

        resp = requests.post(url, files=payload, timeout=30)
        result = resp.json()

        if "error_message" in result and result.get("error_message"):
            raise RuntimeError(result["error_message"])
        return result

    def detect_faces(self, image_path: str) -> list[str]:
        """
        Detecta rostos na imagem e retorna a lista de face_tokens.

        Args:
            image_path: Caminho local da imagem.

        Returns:
            Lista de face_token encontrados.
        """
        path = Path(image_path)
        if not path.exists():
            raise FileNotFoundError(f"Arquivo não encontrado: {image_path}")

        mime_type, _ = mimetypes.guess_type(str(path))
        content_type = mime_type or "image/jpeg"

        with open(path, "rb") as f:
            result = self._post(
                "detect",
                files={"image_file": (path.name, f, content_type)},
            )

        faces = result.get("faces", [])
        return [f["face_token"] for f in faces]

    def create_faceset(self, outer_id: str | None = None) -> dict:
        """
        Cria um FaceSet (grupo de faces) se não existir.

        Args:
            outer_id: Nome customizado do FaceSet (usa self.outer_id se não informado).

        Returns:
            dict com 'success', 'message'.
        """
        oid = outer_id or self.outer_id
        try:
            self._post("faceset/create", files={}, data={"outer_id": oid})
            return {
                "success": True,
                "message": f"FaceSet '{oid}' criado com sucesso.",
            }
        except RuntimeError as e:
            err = str(e).lower()
            if "already exist" in err or "exist" in err or "outer_id" in err:
                return {
                    "success": True,
                    "message": f"FaceSet '{oid}' já existe.",
                }
            return {"success": False, "message": str(e)}

    def register_face(self, image_path: str, person_name: str) -> dict:
        """
        Registra um rosto: detecta, adiciona ao FaceSet e armazena o mapeamento.

        Args:
            image_path: Caminho da imagem.
            person_name: Nome da pessoa.

        Returns:
            dict com 'success', 'message'.
        """
        try:
            face_tokens = self.detect_faces(image_path)
            if not face_tokens:
                return {"success": False, "message": "Nenhum rosto detectado na imagem."}

            face_token = face_tokens[0]

            self._post(
                "faceset/addface",
                files={},
                data={"outer_id": self.outer_id, "face_tokens": face_token},
            )

            self._mapping[face_token] = person_name
            self._save_mapping()

            return {
                "success": True,
                "message": f"Rosto de '{person_name}' registrado com sucesso.",
            }
        except (FileNotFoundError, ValueError, RuntimeError) as e:
            return {"success": False, "message": str(e)}

    def recognize_in_group(self, group_photo_path: str) -> dict:
        """
        Reconhece rostos em uma foto de grupo.
        Para cada rosto detectado, busca no FaceSet e imprime o resultado.

        Args:
            group_photo_path: Caminho da foto de grupo.

        Returns:
            dict com 'success', 'message', 'names', 'details'.
        """
        try:
            face_tokens = self.detect_faces(group_photo_path)
        except (FileNotFoundError, ValueError, RuntimeError) as e:
            return {
                "success": False,
                "message": str(e),
                "names": [],
                "details": [],
            }

        if not face_tokens:
            msg = "Nenhum rosto detectado na foto."
            return {"success": True, "message": msg, "names": [], "details": []}

        names_found: list[str] = []
        details: list[dict] = []

        for i, ft in enumerate(face_tokens):
            if i > 0:
                time.sleep(1.5)  # Evita CONCURRENCY_LIMIT_EXCEEDED do Face++
            try:
                result = self._post(
                    "search",
                    files={},
                    data={"outer_id": self.outer_id, "face_token": ft},
                )
            except RuntimeError:
                continue

            results = result.get("results", [])
            if not results:
                continue

            best = results[0]
            matched_token = best.get("face_token")
            confidence = best.get("confidence", 0)
            if isinstance(confidence, (int, float)):
                conf_pct = round(float(confidence), 1)
            else:
                conf_pct = 0

            if conf_pct < 85.0: 
                continue

            person_name = self._mapping.get(matched_token, "Desconhecido")
            details.append({"name": person_name, "confidence": conf_pct})
            if person_name not in names_found:
                names_found.append(person_name)

            print(f"Encontrei {person_name} com {conf_pct}% de confiança")

        if names_found:
            msg = f"Pessoas encontradas na foto: {', '.join(names_found)}"
        else:
            msg = "Nenhuma pessoa reconhecida na foto."

        return {
            "success": True,
            "message": msg,
            "names": names_found,
            "details": details,
        }

    def create_collection(self) -> dict:
        """Alias para create_faceset (compatibilidade com o frontend)."""
        return self.create_faceset()

    def recognize_face(self, image_path: str, confidence_threshold: float | None = None) -> dict:
        """Alias para recognize_in_group (compatibilidade com o frontend)."""
        return self.recognize_in_group(image_path)


# Compatibilidade com o frontend (mesmos nomes de métodos)
FaceID = FacePlusPlusID


if __name__ == "__main__":
    fp = FacePlusPlusID()

    # 1. Criar FaceSet
    print("--- Criando FaceSet ---")
    r1 = fp.create_faceset()
    print(r1["message"])

    # 2. Registrar rosto
    print("\n--- Registrando rosto ---")
    r2 = fp.register_face(image_path="foto_registro.jpeg", person_name="Fabio")
    print(r2["message"])

    # 3. Reconhecer em foto de grupo
    print("\n--- Reconhecendo em foto de grupo ---")
    r3 = fp.recognize_in_group(group_photo_path="foto_grupo.jpeg")
    print(r3["message"])
    if r3.get("names"):
        print("Encontrados:", ", ".join(r3["names"]))
