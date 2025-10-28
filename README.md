# 🎵 FastAPI Project Management API

This API provides endpoints for managing collaborative music production projects using Supabase as the backend database.  
It includes functionality for creating new projects, managing commits, and linking collaborators.

---

## 🚀 Features

- Create and store new projects in Supabase  
- Manage project metadata (e.g., DAW, genre, BPM, etc.)  
- Built with **FastAPI** for high performance and automatic documentation  
- Secure database connection using environment variables

---

## 🧩 Tech Stack

- **Python 3.10+**
- **FastAPI** – Web framework
- **Supabase** – PostgreSQL backend with REST interface
- **Pydantic** – Data validation
- **dotenv** – Environment variable management

---

## ⚙️ Setup Instructions

### 1. Clone the Repository

```bash
git clone https://github.com/your-username/your-repo-name.git
cd your-repo-name
```

### 2. Create a Virtual Environment

```bash
python3 -m venv venv
source venv/bin/activate  # On Windows use: venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

Make sure your `requirements.txt` includes:
```text
fastapi
uvicorn
supabase
python-dotenv
pydantic
```

### 4. Configure Environment Variables

Create a `.env` file in the root directory with the following:

```bash
SUPABASE_URL=https://your-supabase-url.supabase.co
SUPABASE_KEY=your-supabase-service-role-key
```

> ⚠️ **Note:** The Service Role Key is required for insert operations. Keep it private and never expose it in frontend or public repositories.

---

## ▶️ Running the API

Start the FastAPI server locally:

```bash
uvicorn main:app --reload
```

This will run the server at:
```
http://127.0.0.1:8000
```

You can view the **interactive API docs** at:
- Swagger UI: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- ReDoc: [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)

---

## 📘 Endpoint Documentation

### **POST** `/create-project`

Creates a new project entry in the `projects` table.

#### **Request Body**
```json
{
  "name": "My New Track",
  "owner_id": "1b4e28ba-2fa1-11d2-883f-0016d3cca427",
  "public": true,
  "daw": "Ableton Live",
  "genre": "Electronic",
  "description": "A new collaborative synthwave project",
  "bpm": 120.0,
  "key": "C Minor"
}
```

#### **Successful Response (201)**
```json
{
  "project_id": 42
}
```

#### **Error Response (400)**
```json
{
  "detail": "Failed to insert project file. Ensure project_id, branch_id, and owner are valid UUIDs/IDs: ..."
}
```

---

## 💡 Example Usage

You can test the endpoint using `curl`:

```bash
curl -X POST "http://127.0.0.1:8000/create-project" \
-H "Content-Type: application/json" \
-d '{
  "name": "Collab Synth Project",
  "owner_id": "550e8400-e29b-41d4-a716-446655440000",
  "public": true,
  "daw": "FL Studio",
  "genre": "Lo-Fi",
  "description": "Lo-fi beat experiment",
  "bpm": 90,
  "key": "A Major"
}'
```

Expected response:
```json
{
  "project_id": 101
}
```

---

## 🧪 Testing

To run tests (if configured):

```bash
pytest
```

---

## 🛡️ Notes

- Ensure the `projects` table exists in your Supabase schema with matching column names.  
- All UUIDs must be valid (use `uuid.uuid4()` in Python to generate).  
- You can extend this API by adding endpoints for commits, branches, and collaborators.

---

## 👨‍💻 Author

**Anthony Lamas**  
CSE 142 – Machine Learning @ UCSC  
Email: [your-email@example.com]  
GitHub: [@your-github-handle](https://github.com/your-github-handle)

---
