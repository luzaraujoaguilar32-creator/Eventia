import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.postgres.db import init_postgres
from database.mongodb.db import init_mongo, packages_col, services_col, events_col

def seed_all():
    print("1. Ejecutando schema.sql en PostgreSQL...")
    init_postgres()
    print("   -> PostgreSQL conectado: tablas y roles ('client', 'staff', 'admin') listos.")

    print("2. Conectando a MongoDB y creando índices...")
    init_mongo()
    print("   -> MongoDB conectado e índices creados.")

    if packages_col.count_documents({}) == 0:
        packages_col.insert_many([
            {
                "name": "Paquete Esencial",
                "description": "Ideal para reuniones familiares o cumpleaños íntimos.",
                "price": 12000.0,
                "included_services": ["Salón Jardín por 5 horas", "Mobiliario básico (50 personas)", "Sonido ambiental"]
            },
            {
                "name": "Paquete Ejecutivo",
                "description": "Pensado para graduaciones, XV años y eventos corporativos.",
                "price": 28500.0,
                "included_services": ["Salón Principal por 6 horas", "Banquete 2 tiempos (100 personas)", "DJ e iluminación", "Coordinador de evento"]
            },
            {
                "name": "Paquete Gala Premium",
                "description": "Experiencia completa todo incluido para bodas y grandes eventos.",
                "price": 55000.0,
                "included_services": ["Salón Gran Gala por 8 horas", "Banquete 3 tiempos (200 personas)", "Música en vivo + DJ", "Decoración floral", "Mesa de postres"]
            }
        ])
        print("   -> 3 paquetes insertados en MongoDB.")

    if services_col.count_documents({}) == 0:
        services_col.insert_many([
            {"name": "Banquete por persona", "description": "Menú a 2 tiempos con bebida", "cost": 220.0, "available": True},
            {"name": "DJ e iluminación", "description": "Cabina profesional por 5 horas", "cost": 4500.0, "available": True},
            {"name": "Decoración floral", "description": "Centros de mesa y arco principal", "cost": 3800.0, "available": True},
            {"name": "Fotografía y video", "description": "Cobertura completa del evento", "cost": 6000.0, "available": True}
        ])
        print("   -> 4 servicios insertados en MongoDB.")

    if events_col.count_documents({}) == 0:
        events_col.insert_many([
            {
                "name": "Boda Familia Hernández",
                "event_date": "2026-12-12",
                "schedule": "19:00 - 02:00",
                "space_id": "salon-gran-gala",
                "space_name": "Salón Gran Gala",
                "client_name": "Roberto Hernández",
                "event_type": "Boda",
                "status": "Confirmado"
            },
            {
                "name": "Posada Empresarial TechNL",
                "event_date": "2026-12-18",
                "schedule": "20:00 - 01:00",
                "space_id": "salon-principal",
                "space_name": "Salón Principal",
                "client_name": "TechNL S.A.",
                "event_type": "Corporativo",
                "status": "Confirmado"
            }
        ])
        print("   -> 2 eventos de prueba insertados en MongoDB.")

if __name__ == "__main__":
    seed_all()