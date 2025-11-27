## Requisitos
- Docker & docker-compose

=================================================================
Team Orbit

## Pasos para levantar el proyecto
1. Copiar .env.example y crear .env luego ajustar credenciales.
2. Ejecutar: `docker-compose up --build`
3. La API estará en: http://localhost:8000
4. El frontend estará en: http://localhost:4200
4. Documentación automática (Swagger): http://localhost:8000/api/v1/docs

--- CARACTERÍSTICAS IMPLEMENTADAS ---:

Gestión de Boards (Tableros):
   - Listar todos los tableros
   - Crear nuevo tablero
   - Editar nombre y descripción
   - Eliminar tablero

Gestión de Tables (Listas):
   - Ver todas las listas de un tablero
   - Crear nueva lista
   - Editar nombre de lista
   - Eliminar lista
   - Drag & Drop para reordenar listas

Gestión de Tasks (Tareas):
   - Crear tarea en cualquier lista
   - Editar título, descripción y prioridad
   - Eliminar tarea
   - Marcar como completada
   - Drag & Drop para mover entre listas
   - Indicadores visuales de prioridad

Interfaz tipo Trello:
   - Diseño moderno y responsive
   - Animaciones suaves
   - Drag & Drop intuitivo
   - Modales para edición
   - Navegación entre vistas