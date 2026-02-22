# Sistema GB Chamada v3.0 🥋

Sistema completo de gestão de presença com reconhecimento facial para academias de Jiu-Jitsu, usando Face++ API e persistência SQLAlchemy.

---

## 🎯 Novidades da v3.0

### ✨ Eliminação Total de Dados Mock
- ❌ Removidos 110 linhas de dados fictícios do frontend
- ✅ Persistência real com SQLite via SQLAlchemy
- ✅ Sincronização automática frontend/backend

### 🔄 Operação 100% Database-Driven
- Todos os dados agora são lidos e gravados no banco
- Recarregamento automático após cada operação
- Interface exibe mensagem quando banco está vazio

### 🛠️ Ferramentas de Desenvolvimento
- Script `seed_database.py` para popular dados de teste
- Documentação completa de migração (`MIGRACAO_v3.md`)
- Logs detalhados de sincronização

---

## 🚀 Quick Start

### 1. Instalar Dependências

```bash
pip install -r requirements.txt
```

### 2. Configurar Credenciais Face++

```bash
# Copiar exemplo
copy .env.example .env

# Editar .env com suas chaves
notepad .env
```

### 3. Iniciar Servidor

```bash
python app.py
```

**Saída esperada:**
```
[OK] Banco de dados inicializado.
 * Running on http://127.0.0.1:5000
```

### 4. Popular Banco com Dados de Teste (Opcional)

```bash
# Em outro terminal
python seed_database.py

# Escolha opção 1 (Criar alunos + presenças)
```

### 5. Acessar Sistema

Abra no navegador: **http://localhost:5000/chamada**

---

## 📁 Estrutura do Projeto

```
gb_face/
├── app.py                    # Backend Flask + rotas API
├── models.py                 # Modelos SQLAlchemy (Student, Attendance)
├── face_id.py                # Integração Face++ API
├── seed_database.py          # Script para popular banco
├── requirements.txt          # Dependências Python
├── .env                      # Credenciais (não commitar!)
├── .env.example              # Template de credenciais
│
├── templates/
│   ├── index.html            # Interface simples (legado)
│   └── index2.html           # Interface completa (v3.0)
│
├── gb_chamada.db             # Banco SQLite (gerado automaticamente)
├── face_token_mapping.json   # Mapeamento Face++ (gerado automaticamente)
│
└── docs/
    ├── TUTORIAL.md           # Guia completo de uso
    ├── CHANGELOG.md          # Histórico de versões
    ├── MIGRACAO_v3.md        # Detalhes da migração
    └── README_v3.md          # Este arquivo
```

---

## 🗄️ Estrutura do Banco de Dados

### Tabela: `students`

| Campo | Tipo | Descrição |
|-------|------|-----------|
| id | INTEGER PRIMARY KEY | ID único do aluno |
| name | VARCHAR(200) | Nome completo |
| belt | VARCHAR(50) | Faixa atual |
| stripes | INTEGER | Número de graus |
| dob | DATE | Data de nascimento |
| last_stripe_date | DATE | Data do último grau |
| last_belt_date | DATE | Data da última troca de faixa |
| created_at | DATETIME | Data de cadastro |

### Tabela: `attendance`

| Campo | Tipo | Descrição |
|-------|------|-----------|
| id | INTEGER PRIMARY KEY | ID único |
| student_id | INTEGER FK | Referência ao aluno |
| date | DATE | Data da presença |
| checkin | BOOLEAN | Check-in manual? |
| confirmed | BOOLEAN | Confirmado por IA? |
| created_at | DATETIME | Data de criação |

**Constraint:** `unique_student_date` (não permite duplicatas por aluno/dia)

---

## 🔌 Endpoints da API

### Alunos

#### `GET /api/students`
Retorna todos os alunos com status da semana.

**Resposta:**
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
Cadastra novo aluno (Face++ + Banco).

**Payload (FormData):**
- `person_id`: Nome do aluno
- `image`: Arquivo da foto
- `belt`: Faixa (opcional)

---

### Presença

#### `POST /api/checkin/toggle`
Alterna check-in manual.

**Payload:**
```json
{ "student_id": 1 }
```

#### `POST /api/faces/confirm`
Confirma presença via reconhecimento facial.

**Payload:**
```json
{ "names": ["João Silva", "Maria Santos"] }
```

#### `POST /api/faces/recognize`
Reconhece rostos em foto de turma.

**Payload (FormData):**
- `image`: Arquivo da foto

**Resposta:**
```json
{
  "success": true,
  "names": ["João Silva", "Maria Santos"],
  "details": [
    { "name": "João Silva", "confidence": 92.3 }
  ]
}
```

---

## 🎨 Interface do Usuário

### 🥋 Área do Tatame
- **Banner de aula:** Exibe turma e horário atual
- **Processar chamada:** Upload de foto da turma
- **Modal de resumo:** Lista alunos confirmados

### 👥 Alunos
- **Lista completa:** Visualiza todos os alunos
- **Cadastro:** Formulário + foto + Face++
- **Status semanal:** Grid de presenças (SEG-DOM)
- **Status-dots:**
  - 🟢 Verde: Confirmado por IA
  - 🟡 Amarelo: Check-in manual
  - ⚪ Cinza: Ausente

### 📍 Check-in
- **Cards de alunos:** Lista para check-in rápido
- **Botão toggle:** Fazer/Remover check-in
- **Feedback visual:** Status amarelo após check-in

---

## 🧪 Testes

### Cenário 1: Banco Vazio

1. Delete `gb_chamada.db`
2. Inicie o servidor: `python app.py`
3. Acesse `http://localhost:5000/chamada`
4. **Esperado:** Mensagem "📚 Nenhum aluno matriculado"

### Cenário 2: Cadastrar Primeiro Aluno

1. Clique "👥 Alunos" → "+ NOVO ALUNO"
2. Preencha nome + faixa + foto
3. Clique "Salvar"
4. **Esperado:**
   - Console: `[OK] Aluno 'Nome' cadastrado com sucesso!`
   - Lista atualizada automaticamente
   - Banco contém 1 registro

### Cenário 3: Check-in + Reconhecimento

1. Cadastre 2+ alunos
2. Vá para "📍 Check-in"
3. Faça check-in de 1 aluno (status amarelo)
4. Vá para "🥋 Área do Tatame"
5. Envie foto com os 2 alunos
6. **Esperado:**
   - Modal mostra 2 confirmados
   - Status do aluno com check-in: amarelo → verde
   - Status do aluno sem check-in: cinza → verde

---

## 🐛 Troubleshooting

### Erro: `disk I/O error` (SQLite)

**Causa:** Arquivo de banco corrompido ou permissões

**Solução:**
```bash
rm gb_chamada.db
python app.py
```

### Erro: `CONCURRENCY_LIMIT_EXCEEDED` (Face++)

**Causa:** Limite de requisições simultâneas

**Solução:** Já incluído `time.sleep(1.5)` no código. Se persistir, aumente para `2.0` ou faça upgrade do plano Face++.

### Frontend não carrega alunos

1. Verifique se o servidor está rodando (`http://localhost:5000/api/students`)
2. Abra DevTools (F12) → Console
3. Procure erros de rede ou CORS

### Check-in não persiste

Teste o endpoint manualmente:
```bash
curl -X POST http://localhost:5000/api/checkin/toggle ^
  -H "Content-Type: application/json" ^
  -d "{\"student_id\": 1}"
```

---

## 📚 Documentação Completa

- **Tutorial:** `TUTORIAL.md` - Guia passo a passo
- **Migração:** `MIGRACAO_v3.md` - Detalhes técnicos da v3.0
- **Changelog:** `CHANGELOG.md` - Histórico de versões
- **Seed:** `seed_database.py` - Populador de dados

---

## 🔐 Segurança

### ⚠️ Importante para Produção

O sistema atual é para **desenvolvimento/MVP**. Para produção, adicione:

1. **Autenticação de usuário** (Flask-Login ou JWT)
2. **HTTPS** (certificado SSL/TLS)
3. **Validação de input** (sanitização rigorosa)
4. **Rate limiting** (Flask-Limiter)
5. **Backup automático** do banco SQLite
6. **Logs estruturados** (Python logging)
7. **Variáveis de ambiente** seguras (nunca commitar `.env`)

---

## 🎯 Roadmap

### v3.1 (Próxima)
- [ ] Relatórios de presença por período
- [ ] Exportação para Excel/CSV
- [ ] Filtros de busca na lista de alunos
- [ ] Dashboard de estatísticas

### v3.2
- [ ] Notificações automáticas (e-mail/WhatsApp)
- [ ] Multi-turmas (GB1, GB2, GB3)
- [ ] Sistema de graduação automática
- [ ] Histórico de faixas e graus

### v4.0
- [ ] Autenticação de usuário
- [ ] Painel administrativo
- [ ] Deploy em cloud (Heroku/Railway)
- [ ] App mobile (React Native)

---

## 🤝 Suporte

Para dúvidas ou problemas:

1. Consulte `TUTORIAL.md` primeiro
2. Verifique `MIGRACAO_v3.md` para detalhes técnicos
3. Revise logs no terminal do servidor
4. Teste endpoints com `curl` ou Postman

---

## 📄 Licença

Projeto de uso interno/acadêmico. Não licenciado para uso comercial sem permissão.

---

## 📊 Créditos

- **Face++:** Powered by FacePlusPlus API
- **Flask:** Web framework
- **SQLAlchemy:** ORM
- **SQLite:** Banco de dados

---

**Versão:** 3.0.0  
**Data:** 02/02/2026  
**Status:** ✅ Produção (MVP)
