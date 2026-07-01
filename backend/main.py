import os
import datetime
from datetime import timezone
import asyncio
import random
import functools
import glob
import sys
def safe_print(*args, **kwargs):
    encoding = sys.stdout.encoding or 'utf-8'
    safe_args = []
    for arg in args:
        if isinstance(arg, str):
            safe_args.append(arg.encode(encoding, errors='replace').decode(encoding))
        else:
            safe_args.append(arg)
    import builtins
    builtins.print(*safe_args, flush=True, **kwargs)

print = safe_print

from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from motor.motor_asyncio import AsyncIOMotorClient
from passlib.context import CryptContext
from jose import JWTError, jwt
from fastapi.security import OAuth2PasswordBearer

# Load environment variables from the backend folder explicitly
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ENV_PATH = os.path.join(BASE_DIR, ".env")
load_dotenv(ENV_PATH, override=False)

app = FastAPI(title="Vu AI - University AI Agent API")

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- CONFIG & SECURITY ---
SECRET_KEY = os.getenv("SECRET_KEY", "insecure-dev-key-please-change")
ALGORITHM = "HS256"
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# --- LLM SETUP: Selectable provider ---
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "google").lower()
llm = None
MODEL_NAME = None

class _FallbackLLM:
    async def ainvoke(self, messages):
        pass

if LLM_PROVIDER in ("openai", "gpt", "gpt4", "gpt-4"):
    try:
        MODEL_NAME = os.getenv("OPENAI_MODEL", "gpt-4")
        BASE_URL = os.getenv("OPENAI_BASE_URL")
        print(f"[?] Initializing OpenAI model: {MODEL_NAME}")
        if BASE_URL:
             print(f"   (Base URL: {BASE_URL})")

        try:
            from langchain_openai import ChatOpenAI
            print("   (Using langchain_openai integration)")
            llm = ChatOpenAI(
                model=MODEL_NAME, 
                temperature=0.7, 
                max_tokens=1024,
                base_url=BASE_URL, # Pass explicit base_url if set, otherwise None (defaults to OpenAI)
                api_key=os.getenv("OPENAI_API_KEY")
            )
        except ImportError:
            print("   (Using legacy langchain.chat_models integration)")
            from langchain.chat_models import ChatOpenAI
            llm = ChatOpenAI(
                model=MODEL_NAME, 
                temperature=0.7, 
                max_tokens=1024,
                openai_api_base=BASE_URL, # Legacy param name
                openai_api_key=os.getenv("OPENAI_API_KEY")
            )
            
    except Exception as e:
        print(f"[!] OpenAI Chat model initialization failed: {e}")
        if "insufficient_quota" in str(e) or "billing" in str(e):
            print("   [!] CRITICAL: Your OpenAI API key has run out of credits (Insufficient Quota).")
            print("   -> Please check your billing at https://platform.openai.com/account/billing")
        print("   -> Ensure `openai` and `langchain-openai` packages are installed and `OPENAI_API_KEY` is set.")

elif LLM_PROVIDER in ("ollama", "local", "llama", "llama3"):
    try:
        from langchain_community.chat_models import ChatOllama
        
        MODEL_NAME = os.getenv("OLLAMA_MODEL", "llama3")
        print(f"[?] Initializing Ollama model: {MODEL_NAME}")
        # Default URL is http://localhost:11434
        llm = ChatOllama(model=MODEL_NAME, temperature=0.7)
    except Exception as e:
        print(f"[!] Ollama initialization failed: {e}")
        print("   -> Ensure Ollama is running (http://localhost:11434) and you have pulled a model.")

elif LLM_PROVIDER in ("sambanova", "samba"):
    try:
        from langchain_openai import ChatOpenAI
        
        SAMBANOVA_API_KEY = os.getenv("SAMBANOVA_API_KEY")
        # Default to a reliable model, but allow override
        MODEL_NAME = os.getenv("SAMBANOVA_MODEL", "Meta-Llama-3.1-70B-Instruct")
        BASE_URL = os.getenv("SAMBANOVA_BASE_URL", "https://api.sambanova.ai/v1")
        
        print(f"[(i)] Initializing SambaNova model: {MODEL_NAME}")
        
        if not SAMBANOVA_API_KEY:
             raise ValueError("SAMBANOVA_API_KEY is missing in .env")

        llm = ChatOpenAI(
            base_url=BASE_URL,
            api_key=SAMBANOVA_API_KEY,
            model=MODEL_NAME,
            temperature=0.7,
            max_tokens=1024
        )
    except ImportError:
        print("[!] SambaNova integration not found.")
        print("   -> Please install it with: pip install langchain-community")
    except Exception as e:
        print(f"[!] SambaNova initialization failed: {e}")
        print("   -> Ensure `SAMBANOVA_API_KEY` is set in .env")

elif LLM_PROVIDER in ("google", "gemini", "google_gen", "gemini-pro"):
    try:
        from langchain_google_genai import ChatGoogleGenerativeAI

        MODEL_NAME = os.getenv("GOOGLE_MODEL", "gemini-2.0-flash")
        print(f"[:] Initializing Google Gemini model: {MODEL_NAME}")

        google_api_key = os.getenv("GOOGLE_API_KEY")
        if not google_api_key:
            raise ValueError("GOOGLE_API_KEY is not set in the environment.")

        llm = ChatGoogleGenerativeAI(
            model=MODEL_NAME,
            temperature=0.5,
            max_output_tokens=512,
            google_api_key=google_api_key,
        )
    except ImportError:
        print("[!] Google GenAI integration not found.")
        print("   -> Please install it with: pip install langchain-google-genai")
    except Exception as e:
        print(f"[!] Google Gemini initialization failed: {e}")
        print("   -> Falling back to the local Vignan knowledge base for responses.")

elif LLM_PROVIDER in ("anthropic", "claude"):
    try:
        from langchain_anthropic import ChatAnthropic

        MODEL_NAME = os.getenv("ANTHROPIC_MODEL", "claude-3-opus-20240229")
        print(f"[:] Initializing Anthropic model: {MODEL_NAME}")

        if not os.getenv("ANTHROPIC_API_KEY"):
            raise ValueError("ANTHROPIC_API_KEY is not set in the environment.")

        llm = ChatAnthropic(model=MODEL_NAME, temperature=0.7, max_tokens=1024)
    except ImportError:
        print("[!] Anthropic integration not found.")
        print("   -> Please install it with: pip install langchain-anthropic")
    except Exception as e:
        print(f"[!] Anthropic initialization failed: {e}")

elif LLM_PROVIDER in ("groq",):
    try:
        from langchain_groq import ChatGroq

        MODEL_NAME = os.getenv("GROQ_MODEL", "llama3-70b-8192")
        print(f"[:] Initializing Groq model: {MODEL_NAME}")

        if not os.getenv("GROQ_API_KEY"):
            raise ValueError("GROQ_API_KEY is not set in the environment.")

        llm = ChatGroq(model_name=MODEL_NAME, temperature=0.7)
    except ImportError:
        print("[!] Groq integration not found.")
        print("   -> Please install it with: pip install langchain-groq")
    except Exception as e:
        print(f"[!] Groq initialization failed: {e}")

# Fallback LLM stub if initialization failed or provider is 'offline'
if llm is None:
    if LLM_PROVIDER in ("offline", "demo", "local_kb", "none"):
        print(f"[OK] Running in Offline/Demo mode (knowledge base search).")
        MODEL_NAME = "offline-kb-search"
    else:
        print(f"[!] Could not initialize LLM for provider: {LLM_PROVIDER}")

    class _FallbackImpl(_FallbackLLM):
        async def ainvoke(self, messages):
            class _R:
                def __init__(self, content):
                    self.content = content

            user_prompt = ""
            for m in reversed(messages):
                if getattr(m, "type", "") == "human" or m.__class__.__name__ == "HumanMessage":
                    user_prompt = getattr(m, "content", "")
                    break

            if not user_prompt:
                return _R("Hello! 🎓 How can I help you with Vignan University today?")

            response_content = get_offline_fallback_response(user_prompt)
            return _R(response_content)

    llm = _FallbackImpl()

# --- IN-MEMORY CACHE ---
chat_history_cache = {}

# --- PYDANTIC MODELS ---

class UserRegister(BaseModel):
    username: str
    password: str
    role: str  # student, faculty, visitor, worker, alumni

class UserLogin(BaseModel):
    username: str
    password: str

class ChatRequest(BaseModel):
    user_id: str
    message: str
    role: str

class ChatResponse(BaseModel):
    response: str

class Token(BaseModel):
    access_token: str
    token_type: str
    user_id: str
    role: str
    username: str


# --- SECURITY HELPERS ---
def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password):
    return pwd_context.hash(password)


def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=300)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")


def get_current_user(token: str = Depends(oauth2_scheme)):
    credentials_exception = HTTPException(
        status_code=401,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
        role = payload.get("role")
        if username is None or role is None:
            raise credentials_exception
        return {"username": username, "role": role}
    except JWTError:
        raise credentials_exception


def get_current_admin_user(current_user: dict = Depends(get_current_user)):
    if current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    return current_user


# --- KNOWLEDGE BASE ---
def load_knowledge_base():
    """
    Dynamically loads ALL text files from the 'backend/knowledge/' directory.
    This allows easy addition of new information by simply dropping files.
    """
    combined_knowledge = ""
    knowledge_dir = os.path.join(os.path.dirname(__file__), "knowledge")
    
    # Create directory if it doesn't exist
    if not os.path.exists(knowledge_dir):
        try:
            os.makedirs(knowledge_dir)
            print(f"[i] Created knowledge directory: {knowledge_dir}")
        except Exception as e:
            print(f"[!] Failed to create knowledge dir: {e}")
            return "Vignan University (VFSTR). (Knowledge base error)"

    # Find all text-based files
    files = glob.glob(os.path.join(knowledge_dir, "*.txt")) + \
            glob.glob(os.path.join(knowledge_dir, "*.md"))
    
    if not files:
        print("[!] No knowledge files found in backend/knowledge/")
        return "Vignan University (VFSTR). Location: Guntur. (Default Fallback Info)"

    print(f"[i] Loading knowledge base from {len(files)} files...")
    for file_path in files:
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()
                filename = os.path.basename(file_path)
                combined_knowledge += f"\n\n--- Source: {filename} ---\n{content}"
        except Exception as e:
            print(f"[!] Failed to read {file_path}: {e}")
    
    return combined_knowledge

VIGNAN_KNOWLEDGE_BASE = load_knowledge_base()


def get_offline_fallback_response(user_prompt: str, error_reason: str = None) -> str:
    try:
        knowledge_text = load_knowledge_base()
    except Exception:
        knowledge_text = "Vignan University Vadlamudi Guntur"

    matched_lines = []
    kb_lines = knowledge_text.split("\n")

    prompt_lower = (user_prompt or "").lower()
    keywords = [w.strip("?,.!:()\"'").lower() for w in user_prompt.split() if len(w) > 2]

    topic_aliases = {
        "location": ["location", "located", "address", "campus", "where", "place", "city", "vadlamudi", "guntur"],
        "contact": ["contact", "email", "phone", "website", "call", "reach", "office"],
        "admission": ["admission", "apply", "join", "eligibility", "btech", "mtech", "mba", "mca", "phd"],
        "fees": ["fee", "fees", "scholarship", "cost", "tuition", "hostel"],
        "placement": ["placement", "job", "recruiter", "salary", "internship"],
        "facilities": ["hostel", "facility", "lab", "library", "sports", "health", "wifi"],
    }

    expanded_keywords = set(keywords)
    for topic, aliases in topic_aliases.items():
        if any(alias in prompt_lower for alias in aliases):
            expanded_keywords.update(aliases)
            expanded_keywords.add(topic)

    expanded_keywords = {kw for kw in expanded_keywords if len(kw) > 2}

    for line in kb_lines:
        cleaned_line = line.strip()
        if not cleaned_line or cleaned_line.startswith("--- Source:"):
            continue
        line_lower = cleaned_line.lower()

        score = 0
        for kw in expanded_keywords:
            if kw in line_lower:
                score += 1
        if score > 0:
            matched_lines.append((score, cleaned_line))

    matched_lines.sort(key=lambda x: x[0], reverse=True)

    unique_lines = []
    seen = set()
    for score, line in matched_lines:
        if line not in seen:
            unique_lines.append(line)
            seen.add(line)

    reason_text = ""
    if error_reason:
        reason_text = f" ({error_reason})"

    if unique_lines:
        results_text = "\n".join([f"- {line}" for line in unique_lines[:10]])
        msg = (
            f"✨ **[Offline/Demo Mode{reason_text}]**\n\n"
            "I’m using the local Vignan University knowledge base for this reply. Here is what I found:\n\n"
            f"{results_text}\n\n"
            "⚠️ *To enable full AI-generated answers, add a valid `GOOGLE_API_KEY` in `backend/.env`.*"
        )
    else:
        msg = (
            f"✨ **[Offline/Demo Mode{reason_text}]**\n\n"
            "I couldn’t find an exact match, but here are the main Vignan University details I can share right away:\n\n"
            "- **Name**: Vignan's Foundation for Science, Technology & Research (VFSTR)\n"
            "- **Location**: Vadlamudi, Guntur, Andhra Pradesh, India\n"
            "- **Email**: info@vignan.ac.in | dean_adm@vignan.ac.in\n"
            "- **Website**: [vignan.ac.in](https://vignan.ac.in)\n\n"
            "⚠️ *To enable full AI-generated answers, add a valid `GOOGLE_API_KEY` in `backend/.env`.*"
        )
    return msg


def get_role_prompt(role: str) -> str:
    """
    Generate a system prompt tailored to the user's role with enhanced knowledge base.
    Features: Friendly Persona, Multi-language Support (20+), Role-based custom instructions.
    """
    role = role.lower().strip()

    base_instructions = f"""You are Vu AI, the friendly AI assistant for Vignan University (VFSTR).

**CORE RULES:**
1. **Multi-Language**: Detect user's language and respond in the SAME language.
2. **Knowledge Base**: Use the provided knowledge below. If info not found, say "Check with admin office 🏛️"
3. **Tone**: Friendly, warm, professional. Use emojis occasionally 🎓

**User Role:** {role.upper()}
"""


    role_specific = {
        "student": "Focus: exams, courses, campus life 🎓",
        "faculty": "Focus: research, admin, teaching 👨‍🏫",
        "visitor": "Act as tour guide 🌍",
        "worker": "Help with admin queries 🛠️",
        "admin": "Full access, detailed data 🔑",
    }

    role_text = role_specific.get(role, "Be helpful, guide to right dept.")


    # DYNAMIC LOAD: Reloads files fresh for every request so new data is instant
    current_knowledge = load_knowledge_base()

    return f"""*** KNOWLEDGE BASE [START] ***
{current_knowledge}
*** KNOWLEDGE BASE [END] ***

{base_instructions}

{role_text}"""


# --- DATABASE SETUP & SQLITE FALLBACK ---
import sqlite3

USE_SQLITE = False
SQLITE_DB_PATH = os.path.join(os.path.dirname(__file__), "vu_ai.db")

class SQLiteCursorMock:
    def __init__(self, table_name, query=None, db_path=SQLITE_DB_PATH):
        self.table_name = table_name
        self.query = query or {}
        self.db_path = db_path
        self.sort_field = None
        self.sort_dir = 1
        self.limit_val = None

    def sort(self, field, direction=-1):
        self.sort_field = field
        self.sort_dir = direction
        return self

    def limit(self, val):
        self.limit_val = val
        return self

    async def to_list(self, length=None):
        def _run():
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            c = conn.cursor()
            
            sql = f"SELECT * FROM {self.table_name}"
            params = []
            
            # Build basic WHERE clause
            if self.query:
                where_clauses = []
                for k, v in self.query.items():
                    where_clauses.append(f"{k} = ?")
                    params.append(v)
                sql += " WHERE " + " AND ".join(where_clauses)
            
            # Add sorting
            if self.sort_field:
                order = "ASC" if self.sort_dir == 1 else "DESC"
                sql += f" ORDER BY {self.sort_field} {order}"
            
            # Add limit
            l_val = self.limit_val or length
            if l_val:
                sql += f" LIMIT {l_val}"
                
            c.execute(sql, params)
            rows = c.fetchall()
            conn.close()
            
            results = []
            for r in rows:
                d = dict(r)
                d["_id"] = d["id"] # Mock MongoDB _id
                results.append(d)
            return results
        return await asyncio.to_thread(_run)

class SQLiteCollectionMock:
    def __init__(self, table_name, db_path=SQLITE_DB_PATH):
        self.table_name = table_name
        self.db_path = db_path

    async def find_one(self, query):
        def _run():
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            c = conn.cursor()
            if "username" in query:
                c.execute(f"SELECT * FROM {self.table_name} WHERE username = ?", (query["username"],))
            elif "id" in query:
                c.execute(f"SELECT * FROM {self.table_name} WHERE id = ?", (query["id"],))
            elif "_id" in query:
                c.execute(f"SELECT * FROM {self.table_name} WHERE id = ?", (query["_id"],))
            else:
                where_clauses = []
                params = []
                for k, v in query.items():
                    key = "id" if k == "_id" else k
                    where_clauses.append(f"{key} = ?")
                    params.append(v)
                if where_clauses:
                    c.execute(f"SELECT * FROM {self.table_name} WHERE " + " AND ".join(where_clauses), params)
                else:
                    c.execute(f"SELECT * FROM {self.table_name} LIMIT 1")
            row = c.fetchone()
            conn.close()
            if row:
                res = dict(row)
                res["_id"] = res["id"] # Mock MongoDB _id
                return res
            return None
        return await asyncio.to_thread(_run)

    async def insert_one(self, doc):
        def _run():
            conn = sqlite3.connect(self.db_path)
            c = conn.cursor()
            # Assign an ID if not present
            doc_id = doc.get("_id") or doc.get("id") or str(random.randint(100000000, 999999999))
            if self.table_name == "users":
                c.execute(
                    "INSERT INTO users (id, username, password_hash, role, created_at) VALUES (?, ?, ?, ?, ?)",
                    (doc_id, doc["username"], doc["password_hash"], doc["role"], str(doc.get("created_at", "")))
                )
            else:
                c.execute(
                    "INSERT INTO chats (id, user_id, role, message, response, timestamp) VALUES (?, ?, ?, ?, ?, ?)",
                    (doc_id, doc["user_id"], doc["role"], doc["message"], doc["response"], str(doc.get("timestamp", "")))
                )
            conn.commit()
            conn.close()
            class InsertResult:
                def __init__(self, inserted_id):
                    self.inserted_id = inserted_id
            return InsertResult(doc_id)
        return await asyncio.to_thread(_run)

    def find(self, query=None):
        return SQLiteCursorMock(self.table_name, query, self.db_path)

def init_sqlite_db(db_path=SQLITE_DB_PATH):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id TEXT PRIMARY KEY,
            username TEXT UNIQUE,
            password_hash TEXT,
            role TEXT,
            created_at TEXT
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chats (
            id TEXT PRIMARY KEY,
            user_id TEXT,
            role TEXT,
            message TEXT,
            response TEXT,
            timestamp TEXT
        )
    """)
    conn.commit()
    conn.close()

mongo_uri = os.getenv("MONGO_URI", "mongodb://localhost:27017")
try:
    client = AsyncIOMotorClient(mongo_uri)
    db = client.vu_ai_agent
    users_collection = db.users
    chat_collection = db.chats
    print(f"[OK] MongoDB connection configured: {mongo_uri}")
except Exception as e:
    print(f"[!] MongoDB initialization failed: {e}")


@app.on_event("startup")
async def startup_checks():
    """Check MongoDB and LLM provider connections on startup. Fall back to SQLite if MongoDB is down."""
    global users_collection, chat_collection, USE_SQLITE
    print("\n" + "=" * 60)
    print("[!] VU AI AGENT - STARTUP CHECKS")
    print("=" * 60)

    checks_passed = True

    # 1. Database Check
    try:
        await client.admin.command("ping")
        print("[OK] MongoDB connected and healthy")
    except Exception as e:
        print(f"[X] MongoDB Error: {e}")
        print("   Switching to SQLite database fallback for local persistence...")
        USE_SQLITE = True
        try:
            init_sqlite_db()
            users_collection = SQLiteCollectionMock("users")
            chat_collection = SQLiteCollectionMock("chats")
            print("[OK] SQLite fallback database initialized successfully.")
        except Exception as sqlite_err:
            print(f"[X] SQLite Initialization Error: {sqlite_err}")
            checks_passed = False

    # 2. LLM provider quick check
    if isinstance(llm, _FallbackLLM):
        print(f"[X] LLM provider '{LLM_PROVIDER}' is in fallback mode. Check initialization logs.")
        checks_passed = False
    else:
        try:
            print(f"[?] Checking LLM provider: {LLM_PROVIDER} (model: {MODEL_NAME})")
            test_msg = HumanMessage(content="Hello")
            # A short timeout to avoid blocking startup for too long (30s)
            resp = await asyncio.wait_for(llm.ainvoke([test_msg]), timeout=30)
            ok = getattr(resp, "content", None)

            if ok:
                print(f"[OK] LLM provider '{LLM_PROVIDER}' responding. Model: {MODEL_NAME}")
            else:
                print(f"[!] LLM provider '{LLM_PROVIDER}' did not return valid content. Model: {MODEL_NAME}")
                checks_passed = False
        except asyncio.TimeoutError:
            print(f"[!] LLM check timeout (30s) - Model might be slow or retrying connection.")
            checks_passed = False
        except Exception as e:
            print(f"[X] LLM check failed: {e}")
            checks_passed = False

    print("-" * 60)
    if checks_passed:
        print("[OK] SYSTEM STATUS: OK - Vu AI Agent Ready!\n")
    else:
        print("[X] SYSTEM STATUS: ISSUES DETECTED - Check logs above.\n")


@app.get("/")
async def root():
    """
    Root endpoint that provides a quick status check.
    Returns 'OK' if critical components (DB, LLM) are healthy.
    """
    # 1. Check DB
    db_ok = True
    try:
        await client.admin.command("ping")
    except:
        db_ok = False
        
    # 2. Check LLM
    llm_ok = False
    if llm and getattr(getattr(llm, "__class__", None), "__name__", "") != "_FallbackLLM":
        llm_ok = True

    # 3. Determine Overall Status
    status = "OK" if (db_ok and llm_ok) else "ISSUES"
    
    return {
        "system_status": status,
        "database": "connected" if db_ok else "disconnected",
        "llm_provider": LLM_PROVIDER if llm_ok else "unavailable",
        "selected_model": MODEL_NAME,
    }


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Main chat endpoint. Processes user messages and returns AI responses.
    Supports conversation history and role-based responses.
    """
    user_message = request.message.strip()

    # Validation
    if not user_message:
        return ChatResponse(response="Please ask me something! [!]")

    print("\n[?] New Chat Request")
    print(f"   User: {request.user_id}")
    print(f"   Role: {request.role}")
    print(f"   Message: {user_message[:80]}...")

    try:
        # 1. Build system prompt with knowledge base
        system_text = get_role_prompt(request.role)
        messages = [SystemMessage(content=system_text)]

        # 2. Fetch conversation history, using cache for speed
        if request.user_id in chat_history_cache:
            print("   [History] Loaded from cache")
            messages.extend(chat_history_cache[request.user_id])
        else:
            try:
                history_cursor = (
                    chat_collection.find({"user_id": request.user_id})
                    .sort("timestamp", -1)
                    .limit(3) # Load last 3 exchanges
                )
                history = await history_cursor.to_list(length=3)
                history.reverse()  # Restore chronological order

                cached_messages = []
                for h in history:
                    # Truncate history to prevent context window overflow
                    user_msg_str = (h.get("message") or "")[:500]
                    ai_msg_str = (h.get("response") or "")[:1000]

                    user_msg_obj = HumanMessage(content=user_msg_str)
                    messages.append(user_msg_obj)
                    cached_messages.append(user_msg_obj)

                    if ai_msg_str:
                        ai_msg_obj = AIMessage(content=ai_msg_str)
                        messages.append(ai_msg_obj)
                        cached_messages.append(ai_msg_obj)
                
                chat_history_cache[request.user_id] = cached_messages
                print(f"   [History] Loaded {len(history)} exchanges from DB and cached")
            except Exception as history_error:
                print(f"   [!] History load from DB skipped: {history_error}")
                chat_history_cache[request.user_id] = [] # Init empty cache on error

        # 3. Add current user message
        current_user_message = HumanMessage(content=user_message)
        messages.append(current_user_message)

        # 4. Generate AI Response with timeout and retries
        print("   [LLM] Invoking LLM...")
        try:
            # Retry loop for Rate Limits (429)
            max_retries = 3
            current_retry = 0
            
            while True:
                try:
                    # Timeout set to 30s to allow robust connection while maintaining speed
                    ai_response = await asyncio.wait_for(
                        llm.ainvoke(messages), timeout=30
                    )
                    response_text = ai_response.content.strip()
                    break # Success
                except Exception as inner_e:
                    err_str = str(inner_e).lower()
                    if "429" in err_str or "rate limit" in err_str:
                        current_retry += 1
                        if current_retry > max_retries:
                            raise inner_e
                        
                        # Use exponential backoff with jitter to be more resilient
                        wait_seconds = (2 ** current_retry) + (random.random() * 0.5)
                        print(f"   [!] Rate limit hit. Retrying in {wait_seconds:.2f}s... ({current_retry}/{max_retries})")
                        await asyncio.sleep(wait_seconds)
                    else:
                        raise inner_e

            if not response_text:
                response_text = (
                    "I'm here but having trouble forming a response. "
                    "Please try again! [!]"
                )

            print(f"   [OK] LLM Response: {response_text[:80]}...")

        except asyncio.TimeoutError:
            print("   [Timeout] LLM timeout (10s)")
            response_text = get_offline_fallback_response(user_message, error_reason="Timeout")
        except Exception as llm_error:
            error_msg = str(llm_error).lower()
            print(f"   [X] LLM Error: {error_msg[:100]}")
            response_text = get_offline_fallback_response(user_message, error_reason="LLM Error")

        # 5. Update cache and save to Database
        try:
            # Update in-memory cache
            if request.user_id not in chat_history_cache:
                chat_history_cache[request.user_id] = []
            chat_history_cache[request.user_id].extend([current_user_message, AIMessage(content=response_text)])
            # Keep cache size manageable (e.g., last 4 exchanges)
            if len(chat_history_cache[request.user_id]) > 8:
                chat_history_cache[request.user_id] = chat_history_cache[request.user_id][-8:]
            print("   [Cache] Updated chat history cache")
        except Exception as cache_error:
            print(f"   [!] Cache update failed: {cache_error}")
        try:
            chat_doc = {
                "user_id": request.user_id,
                "role": request.role,
                "message": user_message,
                "response": response_text,
                "timestamp": datetime.datetime.now(datetime.timezone.utc),
            }
            await chat_collection.insert_one(chat_doc)
            print("   [Save] Chat saved to database")
        except Exception as db_error:
            print(f"   [!] Database save failed: {db_error}")

        return ChatResponse(response=response_text)

    except Exception as e:
        print(f"   [X] Critical Error: {e}")
        error_response = (
            "An unexpected error occurred. "
            "Please try again or contact support."
        )
        return ChatResponse(response=error_response)


@app.get("/history/{user_id}")
async def get_history(user_id: str):
    """Retrieve chat history for a user."""
    try:
        cursor = chat_collection.find({"user_id": user_id}).sort("timestamp", 1)
        history = await cursor.to_list(length=100)

        clean_history = []
        for h in history:
            clean_history.append({"role": "user", "content": h.get("message", "")})
            clean_history.append({"role": "ai", "content": h.get("response", "")})

        return {
            "user_id": user_id,
            "message_count": len(clean_history) // 2,
            "history": clean_history,
        }
    except Exception as e:
        print(f"Error retrieving history: {e}")
        return {"user_id": user_id, "message_count": 0, "history": []}


@app.post("/auth/register", response_model=Token)
async def register(user_data: UserRegister):
    """User registration endpoint."""
    try:
        # Check if user exists
        existing = await users_collection.find_one(
            {"username": user_data.username}
        )
        if existing:
            raise HTTPException(
                status_code=400, detail="User already exists"
            )

        # Create new user
        user_doc = {
            "username": user_data.username,
            "password_hash": get_password_hash(user_data.password),
            "role": user_data.role,
            "created_at": datetime.datetime.now(datetime.timezone.utc),
        }
        result = await users_collection.insert_one(user_doc)

        # Create token
        token = create_access_token(
            {
                "sub": user_data.username,
                "role": user_data.role,
                "user_id": str(result.inserted_id),
            }
        )

        return Token(
            access_token=token,
            token_type="bearer",
            user_id=str(result.inserted_id),
            role=user_data.role,
            username=user_data.username,
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Registration failed: {str(e)}"
        )


@app.post("/auth/login", response_model=Token)
async def login(user_data: UserLogin):
    """User login endpoint."""
    try:
        user = await users_collection.find_one(
            {"username": user_data.username}
        )
        if not user or not verify_password(
            user_data.password, user.get("password_hash", "")
        ):
            raise HTTPException(
                status_code=401, detail="Invalid username or password"
            )

        token = create_access_token(
            {
                "sub": user["username"],
                "role": user.get("role", "user"),
                "user_id": str(user.get("_id", "")),
            }
        )

        return Token(
            access_token=token,
            token_type="bearer",
            user_id=str(user.get("_id", "")),
            role=user.get("role", "user"),
            username=user["username"],
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Login failed: {str(e)}"
        )


@app.get("/admin/data")
async def get_admin_data(current_user: dict = Depends(get_current_admin_user)):
    """Admin endpoint to retrieve all users and chats."""
    try:
        users = await users_collection.find().to_list(length=100)
        chats = (
            await chat_collection.find()
            .sort("timestamp", -1)
            .to_list(length=500)
        )

        def serialize(doc):
            if "_id" in doc:
                doc["_id"] = str(doc["_id"])
            return doc

        return {
            "total_users": len(users),
            "total_chats": len(chats),
            "users": [serialize(u) for u in users],
            "chats": [serialize(c) for c in chats],
        }

    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to retrieve admin data: {str(e)}"
        )


@app.get("/health")
async def health_check():
    """Detailed health check for monitoring."""
    health_status = {
        "status": "operational",
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "components": {},
    }

    # Check MongoDB
    try:
        await asyncio.wait_for(
            client.admin.command("ping"), timeout=2
        )
        health_status["components"]["mongodb"] = "healthy"
    except Exception as e:
        health_status["components"]["mongodb"] = f"unhealthy: {str(e)}"
        health_status["status"] = "degraded"

    # LLM provider status (best-effort)
    try:
        llm_cls_name = getattr(getattr(llm, "__class__", None), "__name__", "")
        if llm is None or "FallbackLLM" in llm_cls_name:
             health_status["components"]["llm"] = f"fallback (Provider: {LLM_PROVIDER})"
             health_status["status"] = "degraded"
        else:
             health_status["components"]["llm"] = f"healthy (provider: {LLM_PROVIDER}, model: {MODEL_NAME})"
    except Exception as e:
        health_status["components"]["llm"] = f"unhealthy: {str(e)}"
        health_status["status"] = "degraded"

    return health_status

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
