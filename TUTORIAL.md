# Tutorial: Sistema GB Chamada (v3.0)

Guia completo para usar o sistema de reconhecimento facial com Face++ e persistência SQLAlchemy.

---

## 1. Pré-requisitos

### Conta Face++
- Crie uma conta gratuita em [Face++ Console](https://console.faceplusplus.com/)
- Acesse **API Key & Secret** e copie suas credenciais

### Python
- **Python 3.11 ou 3.12** (⚠️ Python 3.14 ainda não é compatível com SQLAlchemy)
- Dependências instaladas: `pip install -r requirements.txt`

---

## 2. Configuração das Credenciais

### Passo 1: Criar arquivo `.env`

```bash
# Windows PowerShell
Copy-Item .env.example .env
notepad .env

# macOS/Linux
cp .env.example .env
nano .env
```

### Passo 2: Adicionar suas chaves

Edite o arquivo `.env`:

```env
FACEPLUSPLUS_API_KEY=sua_api_key_aqui
FACEPLUSPLUS_API_SECRET=sua_api_secret_aqui
```

⚠️ **Importante**: Nunca compartilhe essas credenciais publicamente!

---

## 3. Instalação das Dependências

### Opção A: Python Global

```bash
py -m pip install -r requirements.txt
```

### Opção B: Ambiente Virtual (Recomendado)

```bash
# Windows
py -3.12 -m venv venv
venv\Scripts\activate
pip install -r requirements.txt

# macOS/Linux
python3.12 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

---

## 4. Inicializar o Banco de Dados

O sistema criará automaticamente o arquivo `gb_chamada.db` na primeira execução:

```bash
py app.py
```

Você verá:

```
✅ Banco de dados inicializado.
 * Running on http://0.0.0.0:5000
```

---

## 5. Usando o Sistema Web

### 5.1. Acessar a Interface

Abra o navegador em:

```
http://localhost:5000/chamada
```

### 5.2. Cadastrar Alunos

1. Clique no menu **"👥 Alunos"**
2. Clique no botão **"+ NOVO ALUNO"**
3. Preencha:
   - **Nome**: Nome completo do aluno
   - **Faixa**: Selecione a faixa atual
   - **Foto**: Clique em **"SELECIONAR FOTO"** e escolha uma foto individual do aluno
4. Clique em **"Salvar"**

⚠️ **Dica**: Use fotos individuais com o rosto bem visível e iluminado.

### 5.3. Realizar Check-in Manual

1. Clique no menu **"📍 Check-in"**
2. Localize o aluno na lista
3. Clique em **"FAZER CHECK-IN"**
4. O status-dot ficará **AMARELO** (⏳ Aguardando Foto)

**Para remover check-in**:
- Clique em **"REMOVER CHECK-IN"** (botão cinza)
- ⚠️ Se o aluno já foi confirmado por foto, não será possível remover.

### 5.4. Processar Foto de Turma (IA)

1. Clique no menu **"🥋 Área do Tatame"**
2. Na seção **"PROCESSAR CHAMADA"**, clique em **"SELECIONAR FOTO"**
3. Escolha a foto da turma
4. Clique em **"PROCESSAR PRESENÇA"**
5. Aguarde o processamento (15-30 segundos)

**Resultado**:
- Modal exibirá quantos alunos foram identificados
- Status-dot dos alunos reconhecidos ficará **VERDE** (✓ Confirmado)
- Se o aluno tinha check-in amarelo, será promovido para verde
- Se não tinha check-in, será marcado diretamente como verde

---

## 6. Lógica de Prioridade de Status

### Cores dos Status-Dots (Dia Atual)

| Cor | Status | Descrição |
|-----|--------|-----------|
| 🟢 **Verde** | Confirmado | Reconhecido pela IA (prioridade máxima) |
| 🟡 **Amarelo** | Check-in | Check-in manual (aguardando foto) |
| 🔵 **Azul** | Presente | Marcação manual antiga |
| ⚪ **Cinza** | Ausente | Sem registro |
| 🟣 **Roxo** | Graduação | Dia de graduação (não pode ser editado) |

### Prioridade

```
Confirmado (Verde) > Check-in (Amarelo) > Presente (Azul) > Ausente
```

---

## 7. Estrutura do Banco de Dados

### Tabela `students`

| Campo | Tipo | Descrição |
|-------|------|-----------|
| id | Integer | ID primário (auto-incremento) |
| name | String(200) | Nome completo |
| belt | String(50) | Faixa (Branca, Azul, etc.) |
| stripes | Integer | Número de graus |
| dob | Date | Data de nascimento |
| last_stripe_date | Date | Data do último grau |
| last_belt_date | Date | Data da última troca de faixa |
| created_at | DateTime | Data de cadastro |

### Tabela `attendance`

| Campo | Tipo | Descrição |
|-------|------|-----------|
| id | Integer | ID primário |
| student_id | Integer | FK para `students.id` |
| date | Date | Data da presença |
| checkin | Boolean | Check-in manual? |
| confirmed | Boolean | Confirmado por IA? |
| created_at | DateTime | Data de criação |

**Constraint**: `unique_student_date` (não permite duplicatas por aluno/dia)

---

## 8. Rotas da API

### Gestão de Alunos

#### `GET /api/students`
Retorna todos os alunos com status da semana atual.

**Resposta**:
```json
{
  "success": true,
  "students": [
    {
      "id": 1,
      "name": "João Silva",
      "belt": "Azul",
      "stripes": 2,
      "week": [1, 1, 0, 1, 0, 0, 0],
      "checkin": false,
      "confirmed": true
    }
  ]
}
```

#### `POST /api/students`
Cadastra novo aluno no banco + Face++.

**Payload** (FormData):
- `person_id`: Nome do aluno
- `image`: Arquivo da foto
- `belt`: Faixa (opcional, default: "Branca")

**Resposta**:
```json
{
  "success": true,
  "message": "Aluno 'João Silva' cadastrado com sucesso!",
  "student": { "id": 1, "name": "João Silva", ... }
}
```

### Gestão de Presença

#### `POST /api/checkin/toggle`
Alterna check-in manual.

**Payload** (JSON):
```json
{ "student_id": 1 }
```

**Resposta**:
```json
{
  "success": true,
  "message": "Check-in realizado para João Silva.",
  "checkin": true
}
```

#### `POST /api/faces/confirm`
Confirma presença via reconhecimento facial (chamado automaticamente pelo frontend).

**Payload** (JSON):
```json
{ "names": ["João Silva", "Maria Santos"] }
```

### Reconhecimento Facial

#### `POST /api/faces/recognize`
Reconhece rostos em foto de turma.

**Payload** (FormData):
- `image`: Arquivo da foto

**Resposta**:
```json
{
  "success": true,
  "message": "2 pessoa(s) encontrada(s).",
  "names": ["João Silva", "Maria Santos"],
  "details": [
    { "name": "João Silva", "confidence": 92.3 }
  ]
}
```

---

## 9. Troubleshooting

### Erro: `CONCURRENCY_LIMIT_EXCEEDED`

**Causa**: Plano gratuito do Face++ tem limite de requisições simultâneas.

**Solução**: O sistema já inclui `time.sleep(1.5)` entre chamadas. Se persistir:
1. Aumente o delay em `face_id.py` (linha ~120):
   ```python
   time.sleep(2.0)  # Era 1.5
   ```
2. Ou faça upgrade do plano Face++.

### Erro: `No module named 'flask_sqlalchemy'`

**Solução**:
```bash
py -m pip install flask-sqlalchemy
```

### Banco de Dados Corrompido

**Solução**: Delete e recrie:
```bash
# Windows
del gb_chamada.db
py app.py

# macOS/Linux
rm gb_chamada.db
python app.py
```

### Rostos Não Detectados

**Dicas**:
- Use fotos com boa iluminação
- Rostos devem ter no mínimo 100x100 pixels
- Evite óculos escuros e máscaras
- Limite de 80% de confiança (configurável em `face_id.py`)

---

## 10. Arquivos Gerados

| Arquivo | Descrição |
|---------|-----------|
| `gb_chamada.db` | Banco de dados SQLite |
| `face_token_mapping.json` | Mapeamento Face++ (face_token → nome) |
| `meu_banco_de_faces/` | (Obsoleto, usado na versão DeepFace) |

---

## 11. Próximos Passos

- [ ] Adicionar relatórios de presença por período
- [ ] Exportar dados para Excel
- [ ] Notificações automáticas para alunos ausentes
- [ ] Integração com WhatsApp

---

## Suporte

Para problemas ou dúvidas:
- Verifique `CHANGELOG.md` para atualizações recentes
- Revise logs no terminal onde `app.py` está rodando
- Consulte [Documentação Face++](https://console.faceplusplus.com/documents/5671270)
