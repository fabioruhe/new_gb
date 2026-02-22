"""
Script para popular o banco de dados com dados de teste.
Execute: python seed_database.py
"""

from datetime import date, timedelta
from app import app, db
from models import Student, Attendance


def seed_students():
    """Cria alunos de exemplo no banco."""
    
    students_data = [
        {"name": "Guilherme Silva", "belt": "Branca", "stripes": 2},
        {"name": "Lucas Pereira", "belt": "Azul", "stripes": 4},
        {"name": "Ana Costa", "belt": "Roxa", "stripes": 0},
        {"name": "Fernanda Oliveira", "belt": "Azul", "stripes": 2},
        {"name": "Roberto Tanque Almeida", "belt": "Marrom", "stripes": 1},
        {"name": "Juliana Mendes", "belt": "Branca", "stripes": 4},
        {"name": "Ricardo Souza", "belt": "Preta", "stripes": 2},
        {"name": "Patrícia Lima", "belt": "Roxa", "stripes": 3},
        {"name": "Diego Rocha", "belt": "Branca", "stripes": 0},
    ]
    
    print("🌱 Populando banco de dados com alunos de exemplo...")
    
    for data in students_data:
        # Verifica se já existe
        existing = Student.query.filter_by(name=data["name"]).first()
        if existing:
            print(f"  ⏭️  {data['name']} já existe, pulando...")
            continue
        
        student = Student(
            name=data["name"],
            belt=data["belt"],
            stripes=data["stripes"],
            dob=date(1990, 1, 1),
            last_stripe_date=date.today() - timedelta(days=30),
            last_belt_date=date.today() - timedelta(days=180),
        )
        db.session.add(student)
        print(f"  ✅ Criado: {data['name']} ({data['belt']}, {data['stripes']} graus)")
    
    db.session.commit()
    print(f"\n✨ {len(students_data)} aluno(s) processado(s)!")


def seed_attendance():
    """Cria registros de presença de exemplo para a semana atual."""
    
    print("\n📋 Criando registros de presença da semana...")
    
    students = Student.query.all()
    if not students:
        print("⚠️  Nenhum aluno encontrado. Execute seed_students() primeiro.")
        return
    
    today = date.today()
    monday = today - timedelta(days=today.weekday())
    
    # Simula presenças aleatórias
    import random
    
    for student in students[:5]:  # Apenas os 5 primeiros para exemplo
        # Adiciona presença em dias aleatórios da semana
        for day_offset in range(5):  # Segunda a sexta
            if random.choice([True, False]):  # 50% de chance
                check_date = monday + timedelta(days=day_offset)
                
                # Verifica se já existe
                existing = Attendance.query.filter_by(
                    student_id=student.id,
                    date=check_date
                ).first()
                
                if not existing:
                    attendance = Attendance(
                        student_id=student.id,
                        date=check_date,
                        checkin=False,
                        confirmed=True  # Simula como já confirmado
                    )
                    db.session.add(attendance)
                    print(f"  ✅ Presença: {student.name} em {check_date.strftime('%d/%m')}")
    
    db.session.commit()
    print("\n✨ Registros de presença criados!")


def clear_database():
    """Limpa todo o banco de dados (CUIDADO!)."""
    
    response = input("\n⚠️  ATENÇÃO: Isso vai DELETAR todos os dados. Confirma? (sim/não): ")
    
    if response.lower() != "sim":
        print("❌ Operação cancelada.")
        return
    
    print("\n🗑️  Limpando banco de dados...")
    
    Attendance.query.delete()
    Student.query.delete()
    db.session.commit()
    
    print("✅ Banco de dados limpo!")


if __name__ == "__main__":
    with app.app_context():
        print("=" * 60)
        print("🌱 SEED DATABASE - Sistema GB Chamada")
        print("=" * 60)
        
        print("\nEscolha uma opção:")
        print("1. Popular com alunos e presenças de exemplo")
        print("2. Apenas criar alunos")
        print("3. Apenas criar presenças")
        print("4. Limpar TUDO (⚠️  Perigoso)")
        print("5. Sair")
        
        choice = input("\nOpção: ").strip()
        
        if choice == "1":
            seed_students()
            seed_attendance()
        elif choice == "2":
            seed_students()
        elif choice == "3":
            seed_attendance()
        elif choice == "4":
            clear_database()
        elif choice == "5":
            print("👋 Até mais!")
        else:
            print("❌ Opção inválida!")
        
        print("\n" + "=" * 60)
        print("✅ Operação concluída!")
        print("=" * 60)
