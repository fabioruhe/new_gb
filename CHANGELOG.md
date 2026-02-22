# Changelog - Sistema GB Chamada

## [v3.0] - 2026-02-02

### ✨ Novidades Principais

#### 1. Correção Crítica: Prioridade Verde sobre Amarelo
- **Problema**: Alunos reconhecidos pela IA permaneciam com status AMARELO (check-in) em vez de VERDE (confirmado).
- **Solução**: Refatoração completa da lógica de renderização para garantir prioridade:
  - `confirmed` (Verde) > `checkin` (Amarelo) > `present` (Cinza)
  - A verificação agora ocorre **primeiro para o dia atual**, antes de aplicar lógica de dias anteriores.

#### 2. Toggle Check-in com UI Inteligente
- **Funcionalidade**: Botões agora alternam entre "FAZER CHECK-IN" e "REMOVER CHECK-IN".
- **Lógica**:
  - Se não tem check-in → Cria registro (amarelo).
  - Se tem check-in mas **não foi confirmado** → Remove registro.
  - Se já foi **confirmado por foto** → Bloqueia remoção (aviso ao usuário).
- **Design**: Botão muda de cor (vermelho → cinza) para indicar estado.

#### 3. Persistência com SQLAlchemy + SQLite
- **Banco de Dados**: Criado arquivo `gb_chamada.db` com duas tabelas:
  - `students`: Armazena dados permanentes dos alunos (id, name, belt, stripes, datas).
  - `attendance`: Registra presenças por dia (student_id, date, checkin, confirmed).
- **Integridade**: Constraint `unique_student_date` evita duplicatas.

### 🔧 Alterações Técnicas

#### Backend (`app.py`)
- **Nova rota**: `GET /api/students` - Retorna alunos com status da semana atual.
- **Nova rota**: `POST /api/students` - Cadastra aluno no banco + Face++.
- **Nova rota**: `POST /api/checkin/toggle` - Alterna check-in com validação de confirmação.
- **Nova rota**: `POST /api/faces/confirm` - Persiste reconhecimento facial no banco.
- **Compatibilidade**: Rotas legadas (`/api/faces/register`, `/api/faces/recognize`) mantidas para `index.html`.

#### Frontend (`index2.html`)
- **`toggleCheckin()`**: Agora faz requisição ao backend e atualiza UI dinamicamente.
- **Reconhecimento Facial**: Após identificação, chama `/api/faces/confirm` automaticamente.
- **Cadastro**: Alterado de `/api/faces/register` para `/api/students` (retorna ID do banco).
- **Renderização**: Lógica de `status-dot` reescrita para priorizar `confirmed` no dia atual.

#### Novos Arquivos
- `models.py`: Definição das tabelas SQLAlchemy.
- `CHANGELOG.md`: Este arquivo.

### 📦 Dependências Atualizadas
```txt
flask-sqlalchemy>=3.0.0
```

### 🎨 Melhorias de UX
- **Títulos nos Status-Dots**: Hover exibe mensagens claras:
  - "✓ Confirmado por Reconhecimento Facial"
  - "⏳ Check-in Manual (Aguardando Foto)"
  - "🎓 Graduação!"
- **Feedback Visual**: Botões desabilitados durante requisições (loading state).
- **Modal de Resumo**: Lista de alunos confirmados após reconhecimento.

### 🐛 Bugs Corrigidos
- **[CRÍTICO]** Status verde não sobrescrevia amarelo → **RESOLVIDO**.
- **[CRÍTICO]** Check-in não podia ser removido → **RESOLVIDO** com toggle.
- **[MÉDIO]** Presença não persistia após reload → **RESOLVIDO** com SQLAlchemy.

---

## [v2.0] - 2026-01-28
- Integração com Face++ API.
- Sistema de check-in manual (amarelo).
- Modal de resumo da chamada.
- Botões de seleção de foto estilizados.

## [v1.0] - 2026-01-20
- MVP com AWS Rekognition.
- Sistema básico de reconhecimento facial.
