"""
Frontend web para o sistema de reconhecimento facial FaceID (Face++) com SQLAlchemy.
"""

import os
import tempfile
from datetime import date, timedelta
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request

load_dotenv(Path(__file__).resolve().parent / ".env")

from face_id import FacePlusPlusID
from models import Attendance, Student, db

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16MB max upload
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///gb_chamada.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)
face_id = FacePlusPlusID()


def get_temp_path(file) -> str | None:
    """Salva o upload em arquivo temporário e retorna o caminho."""
    if not file or file.filename == "":
        return None
    suffix = Path(file.filename).suffix or ".jpg"
    fd, path = tempfile.mkstemp(suffix=suffix)
    try:
        file.save(path)
        return path
    finally:
        os.close(fd)


def cleanup_temp(path: str | None) -> None:
    """Remove arquivo temporário se existir."""
    if path and os.path.exists(path):
        try:
            os.unlink(path)
        except OSError:
            pass


@app.route("/")
def index():
    """Interface principal do sistema GB Chamada."""
    return render_template("index.html")


@app.route("/chamada")
def chamada():
    """Rota alternativa (redireciona para a principal)."""
    return render_template("index.html")


@app.route("/legacy")
def legacy():
    """Interface legada (versão simples)."""
    return render_template("index_old.html")


# ============================================================================
# ROTAS DE GESTÃO DE ALUNOS E PRESENÇA (SQLAlchemy)
# ============================================================================


@app.route("/api/students", methods=["GET"])
def api_get_students():
    """Retorna todos os alunos com status de presença da semana atual."""
    students = Student.query.all()
    today = date.today()
    
    result = []
    for student in students:
        student_dict = student.to_dict()
        
        # Busca presença da semana atual (Segunda=0 até Domingo=6)
        week_status = [0] * 7  # Inicializa array [SEG, TER, QUA, QUI, SEX, SAB, DOM]
        
        # Calcula a segunda-feira da semana atual
        today_weekday = today.weekday()  # 0=Segunda, 6=Domingo
        monday = today - timedelta(days=today_weekday)
        
        # Para cada dia da semana (0-6)
        for day_index in range(7):
            check_date = monday + timedelta(days=day_index)
            attendance = Attendance.query.filter_by(
                student_id=student.id,
                date=check_date
            ).first()
            
            if attendance:
                if attendance.confirmed or attendance.checkin:
                    week_status[day_index] = 1  # Marca presença (frontend decide cor)
        
        student_dict["week"] = week_status
        student_dict["checkin"] = False
        student_dict["confirmed"] = False
        
        # Status do dia atual
        today_attendance = Attendance.query.filter_by(
            student_id=student.id,
            date=today
        ).first()
        
        if today_attendance:
            student_dict["checkin"] = today_attendance.checkin
            student_dict["confirmed"] = today_attendance.confirmed
        
        result.append(student_dict)
    
    return jsonify({"success": True, "students": result})


@app.route("/api/students", methods=["POST"])
def api_create_student():
    """Cria um novo aluno e registra no Face++."""
    file = request.files.get("image")
    person_name = request.form.get("person_id", "").strip()
    belt = request.form.get("belt", "Branca")
    stripes = int(request.form.get("stripes", "0"))

    if not person_name:
        return jsonify({"success": False, "message": "Informe o nome do aluno."})

    # Registra no Face++
    path = get_temp_path(file)
    if not path:
        return jsonify({"success": False, "message": "Nenhuma imagem enviada."})

    try:
        face_result = face_id.register_face(image_path=path, person_name=person_name)
        
        if not face_result.get("success"):
            return jsonify(face_result)

        # Sucesso no Face++, cria no banco
        student = Student(
            name=person_name,
            belt=belt,
            stripes=stripes,
            dob=date(1990, 1, 1),
            last_stripe_date=date.today(),
            last_belt_date=date.today(),
        )
        db.session.add(student)
        db.session.commit()

        return jsonify({
            "success": True,
            "message": f"Aluno '{person_name}' cadastrado com sucesso!",
            "student": student.to_dict()
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "message": str(e)})
    finally:
        cleanup_temp(path)


@app.route("/api/students/<int:student_id>", methods=["PUT"])
def api_update_student(student_id):
    """Atualiza dados de um aluno existente."""
    student = Student.query.get(student_id)
    
    if not student:
        return jsonify({"success": False, "message": "Aluno não encontrado."})

    person_name = request.form.get("person_id", "").strip()
    belt = request.form.get("belt")
    stripes = request.form.get("stripes")

    if not person_name:
        return jsonify({"success": False, "message": "Informe o nome do aluno."})

    try:
        # Atualiza dados básicos
        student.name = person_name
        if belt:
            student.belt = belt
        if stripes:
            student.stripes = int(stripes)

        # Se foi enviada uma nova foto, atualiza no Face++
        file = request.files.get("image")
        if file and file.filename:
            path = get_temp_path(file)
            try:
                face_result = face_id.register_face(image_path=path, person_name=person_name)
                
                if not face_result.get("success"):
                    return jsonify({
                        "success": False,
                        "message": f"Erro ao atualizar foto no Face++: {face_result.get('message')}"
                    })
            finally:
                cleanup_temp(path)

        db.session.commit()

        return jsonify({
            "success": True,
            "message": f"Aluno '{person_name}' atualizado com sucesso!",
            "student": student.to_dict()
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "message": str(e)})


@app.route("/api/checkin/toggle", methods=["POST"])
def api_toggle_checkin():
    """Alterna o status de check-in de um aluno para o dia atual."""
    data = request.get_json()
    student_id = data.get("student_id")
    
    if not student_id:
        return jsonify({"success": False, "message": "student_id obrigatório."})

    student = Student.query.get(student_id)
    if not student:
        return jsonify({"success": False, "message": "Aluno não encontrado."})

    today = date.today()
    attendance = Attendance.query.filter_by(
        student_id=student_id,
        date=today
    ).first()

    if not attendance:
        # Criar novo registro de check-in
        attendance = Attendance(
            student_id=student_id,
            date=today,
            checkin=True,
            confirmed=False
        )
        db.session.add(attendance)
        db.session.commit()
        return jsonify({
            "success": True,
            "message": f"Check-in realizado para {student.name}.",
            "checkin": True
        })
    else:
        # Toggle: se tinha check-in, remove (mas só se não foi confirmado)
        if attendance.checkin and not attendance.confirmed:
            db.session.delete(attendance)
            db.session.commit()
            return jsonify({
                "success": True,
                "message": f"Check-in removido para {student.name}.",
                "checkin": False
            })
        elif not attendance.checkin:
            # Reativar check-in
            attendance.checkin = True
            db.session.commit()
            return jsonify({
                "success": True,
                "message": f"Check-in reativado para {student.name}.",
                "checkin": True
            })
        else:
            # Já foi confirmado por foto, não pode remover
            return jsonify({
                "success": False,
                "message": "Não é possível remover: presença já confirmada por foto."
            })


@app.route("/api/faces/confirm", methods=["POST"])
def api_confirm_attendance():
    """Marca alunos reconhecidos como confirmados no banco."""
    data = request.get_json()
    recognized_names = data.get("names", [])
    
    if not recognized_names:
        return jsonify({"success": False, "message": "Nenhum nome fornecido."})

    today = date.today()
    confirmed_count = 0

    for name in recognized_names:
        student = Student.query.filter(
            db.func.lower(Student.name) == name.lower().strip()
        ).first()

        if not student:
            continue

        attendance = Attendance.query.filter_by(
            student_id=student.id,
            date=today
        ).first()

        if not attendance:
            # Cria novo registro confirmado
            attendance = Attendance(
                student_id=student.id,
                date=today,
                checkin=False,
                confirmed=True
            )
            db.session.add(attendance)
        else:
            # Atualiza para confirmado
            attendance.confirmed = True

        confirmed_count += 1

    db.session.commit()

    return jsonify({
        "success": True,
        "message": f"{confirmed_count} aluno(s) confirmado(s).",
        "count": confirmed_count
    })


# ============================================================================
# ROTAS LEGADAS (Compatibilidade com index.html)
# ============================================================================


@app.route("/api/collection/create", methods=["POST"])
def api_create_collection():
    result = face_id.create_collection()
    return jsonify(result)


@app.route("/api/faces/register", methods=["POST"])
def api_register_face():
    """Rota legada - apenas registra no Face++ sem salvar no banco."""
    file = request.files.get("image")
    person_id = request.form.get("person_id", "").strip()

    if not person_id:
        return jsonify({"success": False, "message": "Informe o nome da pessoa."})

    path = get_temp_path(file)
    if not path:
        return jsonify({"success": False, "message": "Nenhuma imagem enviada."})

    try:
        result = face_id.register_face(image_path=path, person_name=person_id)
        return jsonify(result)
    finally:
        cleanup_temp(path)


@app.route("/api/faces/recognize", methods=["POST"])
def api_recognize_face():
    """Rota legada - apenas reconhece sem atualizar banco."""
    file = request.files.get("image")

    path = get_temp_path(file)
    if not path:
        return jsonify({
            "success": False,
            "message": "Nenhuma imagem enviada.",
            "names": [],
            "details": [],
        })

    try:
        result = face_id.recognize_in_group(group_photo_path=path)
        return jsonify(result)
    finally:
        cleanup_temp(path)


def check_credentials() -> bool:
    """Verifica se as credenciais Face++ estão configuradas."""
    key = os.getenv("FACEPLUSPLUS_API_KEY")
    secret = os.getenv("FACEPLUSPLUS_API_SECRET")
    if not key or not secret:
        print("\n" + "=" * 60)
        print("ERRO: Credenciais Face++ não encontradas!")
        print("=" * 60)
        print("1. Crie/edite o arquivo .env na pasta do projeto")
        print("2. Adicione:")
        print("   FACEPLUSPLUS_API_KEY=sua_api_key")
        print("   FACEPLUSPLUS_API_SECRET=sua_api_secret")
        print("3. Obtenha as chaves em: https://console.faceplusplus.com/")
        print("=" * 60 + "\n")
        return False
    return True


if __name__ == "__main__":
    with app.app_context():
        db.create_all()
        print("[OK] Banco de dados inicializado.")
    
    if check_credentials():
        app.run(debug=True, host="0.0.0.0", port=5000)
