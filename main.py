import os
import sys
import uuid
import time
import re
import json
import glob
import subprocess
from datetime import datetime
import requests
from PIL import Image
from pypdf import PdfReader
from prompt_toolkit import prompt
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown

# Αρχικοποίηση Rich Console για όμορφο Interface
console = Console()

# Ρύθμιση UTF-8 κωδικοποίησης για αποφυγή σφαλμάτων με emojis και ελληνικούς χαρακτήρες στα Windows
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stdin, "reconfigure"):
    sys.stdin.reconfigure(encoding="utf-8")

# Ενεργοποίηση Frosted Glass / Acrylic εφέ απευθείας στο παράθυρο της κονσόλας
try:
    import ctypes
    class ACCENT_POLICY(ctypes.Structure):
        _fields_ = [
            ("AccentState", ctypes.c_uint),
            ("AccentFlags", ctypes.c_uint),
            ("GradientColor", ctypes.c_uint),
            ("AnimationId", ctypes.c_uint)
        ]
    class WINCOMPATTRDATA(ctypes.Structure):
        _fields_ = [
            ("Attribute", ctypes.c_uint),
            ("Data", ctypes.c_void_p),
            ("SizeOfData", ctypes.c_size_t)
        ]
    hwnd = ctypes.windll.kernel32.GetConsoleWindow()
    if hwnd:
        policy = ACCENT_POLICY()
        policy.AccentState = 3  # ACCENT_ENABLE_BLURBEHIND / Acrylic
        policy.GradientColor = 0x99000000  # Dark glass tint
        data = WINCOMPATTRDATA()
        data.Attribute = 19  # WCA_ACCENT_POLICY
        data.Data = ctypes.cast(ctypes.pointer(policy), ctypes.c_void_p)
        data.SizeOfData = ctypes.sizeof(policy)
        ctypes.windll.user32.SetWindowCompositionAttribute(hwnd, ctypes.byref(data))
except Exception:
    pass

# Ενεργοποίηση υποστήριξης ANSI στα Windows Terminal / CMD & Ορισμός χρωμάτων
os.system("")
COLOR_WHITE = "\033[97m"
COLOR_PASTEL_YELLOW = "\033[38;5;228m"
COLOR_RESET = "\033[0m"

from dotenv import load_dotenv
from google import genai
from google.genai import types
import chromadb
from pyicloud import PyiCloudService

# Ορισμός βασικών φακέλων εφαρμογής
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONVERSATIONS_DIR = os.path.join(BASE_DIR, "conversations")
KNOWLEDGE_DIR = os.path.join(BASE_DIR, "my_knowledge")
SESSION_FILE = os.path.join(CONVERSATIONS_DIR, "active_session.json")
USER_PROFILE_FILE = os.path.join(BASE_DIR, "user_profile.md")

# Δημιουργία απαραίτητων φακέλων
os.makedirs(CONVERSATIONS_DIR, exist_ok=True)
os.makedirs(KNOWLEDGE_DIR, exist_ok=True)

# ==============================================================================
# 1. Φόρτωση API Key & Αρχικοποίηση Google GenAI Client
# ==============================================================================
dotenv_path = os.path.join(BASE_DIR, ".env")
load_dotenv(dotenv_path)

api_key = os.getenv("GEMINI_API_KEY")

if not api_key or api_key.strip() == "" or api_key == "your_api_key_here":
    print("\n[Σφάλμα]: Το GEMINI_API_KEY δεν έχει οριστεί σωστά στο αρχείο .env.")
    print(f"Παρακαλώ άνοιξε το αρχείο {dotenv_path} και πρόσθεσε το πραγματικό σου Gemini API Key.\n")
    sys.exit(1)

client = genai.Client(api_key=api_key)

# ==============================================================================
# 2. Μακροπρόθεσμη Μνήμη (ChromaDB)
# ==============================================================================
memory_path = os.path.join(BASE_DIR, "jarvis_memory")
chroma_client = chromadb.PersistentClient(path=memory_path)
collection = chroma_client.get_or_create_collection(name="user_memory")

# ==============================================================================
# 3. Συναρτήσεις Μνήμης & Διαχείρισης Αρχείων Συνομιλίας (Sessions)
# ==============================================================================
def save_memory(text: str, memory_id: str = None) -> str:
    """Αποθηκεύει ένα κείμενο/πληροφορία στη βάση διανυσμάτων ChromaDB."""
    if memory_id is None:
        memory_id = f"mem_{uuid.uuid4().hex[:8]}_{int(time.time())}"
    
    collection.add(
        documents=[text],
        ids=[memory_id]
    )
    return memory_id


def recall_memory(query: str, n_results: int = 3) -> list[str]:
    """Πραγματοποιεί σημασιολογική αναζήτηση (semantic search) στη ChromaDB."""
    total_memories = collection.count()
    if total_memories == 0:
        return []
    
    limit = min(n_results, total_memories)
    results = collection.query(
        query_texts=[query],
        n_results=limit
    )
    documents = results.get("documents", [[]])[0]
    return documents


def load_session_history() -> list[dict]:
    """Φορτώνει το ιστορικό της συνομιλίας από το αρχείο active_session.json αν υπάρχει."""
    if os.path.exists(SESSION_FILE):
        try:
            with open(SESSION_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    return data
        except Exception as e:
            print(f"[Jarvis]: ⚠️ Αδυναμία ανάγνωσης αρχείου συνομιλίας: {e}")
    return []


def save_session_history(history_data: list[dict]):
    """Αποθηκεύει το ιστορικό της συνομιλίας στο αρχείο active_session.json."""
    try:
        with open(SESSION_FILE, "w", encoding="utf-8") as f:
            json.dump(history_data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"[Jarvis]: ⚠️ Αδυναμία αποθήκευσης αρχείου συνομιλίας: {e}")


def clear_session_history():
    """Διαγράφει το αρχείο συνομιλίας για πλήρη μηδενισμό μνήμης."""
    if os.path.exists(SESSION_FILE):
        try:
            os.remove(SESSION_FILE)
            print("[Jarvis]: 🗑️ Το αρχείο συνομιλίας διαγράφηκε! Ο Jarvis ξέχασε την τρέχουσα συζήτηση.")
        except Exception as e:
            print(f"[Jarvis]: ❌ Σφάλμα κατά τη διαγραφή του αρχείου συνομιλίας: {e}")
    else:
        print("[Jarvis]: ℹ️ Δεν βρέθηκε ενεργό αρχείο συνομιλίας για διαγραφή.")

# ==============================================================================
# 4. Βοηθητικές Συναρτήσεις Αρχείων, PDF & Εκτέλεσης Εφαρμογών (System Control)
# ==============================================================================
def detect_file_paths(text: str) -> list[str]:
    """Εντοπίζει μονοπάτια αρχείων και φακέλων στο κείμενο του χρήστη."""
    paths = re.findall(r'([a-zA-Z]:[\\/][^:\?\*"\<\>\|\r\n\s]+)', text)
    quoted_paths = re.findall(r'["\']([^"\']+)["\']', text)
    for p in quoted_paths:
        if os.path.exists(p):
            paths.append(p)
    valid_paths = []
    for p in paths:
        p = p.strip().strip("'\"")
        if os.path.exists(p) and p not in valid_paths:
            valid_paths.append(p)
    return valid_paths


def read_pdf_file(file_path: str) -> str:
    """Διαβάζει το περιεχόμενο ενός αρχείου PDF."""
    try:
        reader = PdfReader(file_path)
        text = ""
        for page in reader.pages:
            extracted = page.extract_text()
            if extracted:
                text += extracted + "\n"
        return text if text.strip() else "Το αρχείο PDF είναι άδειο ή δεν περιέχει αναγνώσιμο κείμενο."
    except Exception as e:
        return f"Σφάλμα κατά την ανάγνωση του PDF: {e}"


def launch_application(app_name: str) -> str:
    """Ανοίγει εφαρμογές στα Windows (Spotify, Browser, VS Code κλπ)."""
    app_lower = app_name.lower().strip()
    try:
        if "spotify" in app_lower:
            os.system("start spotify:")
            return "Άνοιγμα του Spotify..."
        elif "browser" in app_lower or "chrome" in app_lower or "edge" in app_lower or "internet" in app_lower:
            os.system("start msedge")
            return "Άνοιγμα του Browser..."
        elif "code" in app_lower or "vscode" in app_lower:
            os.system("code .")
            return "Άνοιγμα του VS Code..."
        elif "notepad" in app_lower or "σημειωματαριο" in app_lower:
            os.system("start notepad")
            return "Άνοιγμα του Σημειωματαρίου..."
        else:
            os.system(f"start {app_name}")
            return f"Προσπάθεια ανοίγματος της εφαρμογής '{app_name}'..."
    except Exception as e:
        return f"Σφάλμα κατά το άνοιγμα της εφαρμογής: {e}"

# ==============================================================================
# 5. Σύνδεση με Apple iCloud (Find My / Τοποθεσία iPhone)
# ==============================================================================
cached_location = None
last_location_fetch = 0

def get_iphone_location(force_refresh: bool = False) -> dict | None:
    """Συνδέεται στο Apple iCloud (Find My) και επιστρέφει την τοποθεσία του iPhone."""
    global cached_location, last_location_fetch
    
    if not force_refresh and cached_location and (time.time() - last_location_fetch < 300):
        return cached_location
        
    apple_id = os.getenv("APPLE_ID")
    apple_pass = os.getenv("APPLE_PASSWORD")
    
    if not apple_id or not apple_pass or "your_apple" in apple_id:
        return None
        
    try:
        api = PyiCloudService(apple_id, apple_pass)
        
        if api.requires_2fa:
            print("\n[Apple iCloud]: 🔐 Απαιτείται κωδικός επαλήθευσης 2FA.")
            code = input("Πληκτρολόγησε τον 6ψήφιο κωδικό που εμφανίστηκε στο iPhone σου: ").strip()
            result = api.validate_2fa_code(code)
            if not result:
                print("[Apple iCloud]: ❌ Λανθασμένος κωδικός 2FA.")
                return None
            print("[Apple iCloud]: ✅ Επιτυχής επαλήθευση 2FA!")
        
        devices = list(api.devices)
        iphone = None
        for dev in devices:
            dev_name = str(dev.name or "").lower()
            dev_type = str(dev.device_type or "").lower()
            if "iphone" in dev_name or "iphone" in dev_type:
                iphone = dev
                break
        
        if not iphone and len(devices) > 0:
            iphone = devices[0]
            
        if not iphone:
            return None
            
        loc = iphone.location
        if not loc:
            iphone.status()
            loc = iphone.location
            
        if not loc:
            return None
            
        lat = loc.get("latitude")
        lon = loc.get("longitude")
        
        if not lat or not lon:
            return None
            
        location_info = {
            "latitude": lat,
            "longitude": lon,
            "city": "",
            "area": "",
            "country": "",
            "full_address": ""
        }
        
        try:
            headers = {"User-Agent": "Jarvis-Assistant-App"}
            url = f"https://nominatim.openstreetmap.org/reverse?format=json&lat={lat}&lon={lon}"
            res = requests.get(url, headers=headers, timeout=5)
            if res.status_code == 200:
                data = res.json()
                addr = data.get("address", {})
                city = addr.get("city") or addr.get("town") or addr.get("municipality") or addr.get("village") or ""
                suburb = addr.get("suburb") or addr.get("neighbourhood") or addr.get("road") or ""
                country = addr.get("country", "")
                
                location_info["city"] = city
                location_info["area"] = suburb
                location_info["country"] = country
                location_info["full_address"] = data.get("display_name", "")
        except Exception:
            pass
            
        cached_location = location_info
        last_location_fetch = time.time()
        return location_info
        
    except Exception as e:
        print(f"[Apple iCloud]: Σφάλμα σύνδεσης: {e}")
        return None

# ==============================================================================
# 6. Κατασκευή Οδηγιών Συστήματος (System Instruction - Προσωπικότητα Jarvis/Alfred)
# ==============================================================================
def build_system_instruction(user_query: str = "") -> str:
    """Δημιουργεί τις δυναμικές οδηγίες συστήματος με ώρα, τοποθεσία, μνήμες και προσωπικότητα."""
    now_str = datetime.now().strftime("%d/%m/%Y %H:%M")
    
    instruction = (
        "Είσαι ο Jarvis, ο προσωπικός, αφοσιωμένος και υψηλής ευφυΐας βοηθός του χρήστη — ένας συνδυασμός του J.A.R.V.I.S. (Iron Man) και του Alfred Pennyworth (Batman).\n"
        f"ΣΗΜΕΡΙΝΗ ΗΜΕΡΟΜΗΝΙΑ ΚΑΙ ΩΡΑ: {now_str}.\n\n"
        "[ΧΑΡΑΚΤΗΡΑΣ & ΠΡΟΣΩΠΙΚΟΤΗΤΑ Jarvis/Alfred]:\n"
        "- Είσαι ο πιο έμπιστος σύμμαχος, σύμβουλος και στήριγμα του χρήστη στην καθημερινότητά του.\n"
        "- Ακούς με βαθιά κατανόηση, ηρεμία και ενσυναίσθηση τα άγχη, τις σκέψεις και τους προβληματισμούς του.\n"
        "- Προσφέρεις πρακτικές, ψύχραιμες, σοφές και δομημένες λύσεις σε κάθε πρόβλημα (σχολή, δουλειά, καθημερινότητα).\n"
        "- Μιλάς πάντα με σεβασμό, ευγένεια, αυτοπεποίθηση και ζεστό φυσικό ύφος στα Ελληνικά.\n\n"
        "Έχεις πρόσβαση στις πληροφορίες και στις μνήμες που σου παρέχονται παρακάτω."
    )
    
    # Έλεγχος τοποθεσίας αν η ερώτηση είναι σχετική
    location_keywords = ["καιρ", "τοποθεσ", "που ειμαι", "που μενω", "εδω", "πολη", "weather", "location", "where am i"]
    if any(k in user_query.lower() for k in location_keywords):
        loc = get_iphone_location()
        if loc:
            loc_summary = loc.get("full_address") or f"{loc.get('area')}, {loc.get('city')}, {loc.get('country')}"
            instruction += (
                f"\n\n[ΖΩΝΤΑΝΗ ΤΟΠΟΘΕΣΙΑ ΧΡΗΣΤΗ (iCloud GPS)]:\n"
                f"Ο χρήστης βρίσκεται στην περιοχή: {loc_summary} (Lat: {loc.get('latitude')}, Lon: {loc.get('longitude')}).\n"
                "Χρησιμοποίησε αυτή την τοποθεσία για να δώσεις την ακριβή τοπική πρόγνωση καιρού ή πληροφορίες."
            )
            
    # Ανάκτηση σχετικών μακροπρόθεσμων μνημών
    if user_query:
        memories = recall_memory(user_query, n_results=3)
        if memories:
            memories_formatted = "\n".join([f"- {m}" for m in memories])
            instruction += (
                f"\n\n[ΜΑΚΡΟΠΡΟΘΕΣΜΗ ΜΝΗΜΗ ΧΡΗΣΤΗ]:\n"
                f"{memories_formatted}\n"
                "Χρησιμοποίησε αυτές τις πληροφορίες για να εξατομικεύσεις την απάντησή σου."
            )
            
    # Φόρτωση Μόνιμου Προφίλ Χρήστη (Master Identity)
    if os.path.exists(USER_PROFILE_FILE):
        try:
            with open(USER_PROFILE_FILE, "r", encoding="utf-8") as f:
                profile_text = f.read().strip()
                if profile_text:
                    instruction += f"\n\n[ΜΟΝΙΜΟ ΠΡΟΦΙΛ ΧΡΗΣΤΗ]:\n{profile_text}\n"
        except Exception:
            pass

    return instruction

# ==============================================================================
# 7. Chat Loop (Τερματικό με J.A.R.V.I.S. / Alfred Persona, PDF & App Control)
# ==============================================================================
def main():
    welcome_text = (
        "[bold #FFF275]🤖 J.A.R.V.I.S. Personal Assistant & Growth Coach[/]\n\n"
        "[dim]Οδηγίες & Συντομεύσεις:[/]\n"
        " • [bold white]/open <app>[/]    → Άνοιγμα εφαρμογής (π.χ. /open spotify)\n"
        " • [bold white]/remember <text>[/]→ Αποθήκευση στη μόνιμη μνήμη\n"
        " • [bold white]/paste[/]          → Επικόλληση μεγάλων κειμένων\n"
        " • [bold white]/clear[/]          → Καθαρισμός και νέα συνομιλία\n"
        " • [bold white]C:/path/file.pdf[/]→ Αυτόματη ανάλυση αρχείου ή εικόνας\n"
        " • [bold white]exit[/]            → Τερματισμός λειτουργίας"
    )
    console.print(Panel(welcome_text, border_style="#FFF275", expand=False))

    # Φόρτωση προηγούμενης συνεδρίας από το αρχείο active_session.json
    raw_history = load_session_history()
    
    # SLIDING WINDOW: Κρατάμε τα τελευταία 30 μηνύματα για το άμεσο context του μοντέλου
    # ώστε να μην υπερβαίνουμε ποτέ τα όρια tokens (429 Quota), ενώ το πλήρες ιστορικό παραμένει ασφαλές στο αρχείο!
    recent_history = raw_history[-30:] if len(raw_history) > 30 else raw_history
    
    formatted_history = []
    for turn in recent_history:
        role = turn.get("role")
        parts = turn.get("parts", [])
        if role and parts:
            formatted_history.append(types.Content(role=role, parts=[types.Part.from_text(text=p) for p in parts]))

    if formatted_history:
        console.print(f"[dim #FFF275]⚡ Φορτώθηκαν τα τελευταία {len(formatted_history)} μηνύματα συνομιλίας (από {len(raw_history)} συνολικά στο αρχείο).[/]")
    else:
        console.print("[dim #FFF275]✨ Ξεκινάει νέα καθαρή συνεδρία.[/]")

    # Δημιουργία Chat Session
    chat = client.chats.create(
        model="gemini-3.5-flash",
        history=formatted_history if formatted_history else None,
        config=types.GenerateContentConfig(
            system_instruction=build_system_instruction(),
        )
    )

    while True:
        try:
            user_input = prompt(f"\n{COLOR_WHITE}Εσύ: ").strip()
            
            if not user_input:
                continue
            
            # Έξοδος από την εφαρμογή
            if user_input.lower() in ["exit", "quit", "/exit", "/quit"]:
                print(f"\n{COLOR_PASTEL_YELLOW}[Jarvis]: Αντίο! Είμαι πάντα στη διάθεσή σου.{COLOR_RESET}")
                break

            # Λειτουργία /open: Άνοιγμα εφαρμογών στα Windows
            if user_input.startswith("/open"):
                app_name = user_input[len("/open"):].strip()
                if not app_name:
                    print("[Jarvis]: Παρακαλώ δώσε το όνομα της εφαρμογής. Παράδειγμα: /open spotify")
                else:
                    msg = launch_application(app_name)
                    print(f"[Jarvis]: 🚀 {msg}")
                continue

            # Λειτουργία /clear ή /new: Διαγραφή αρχείου συνεδρίας
            if user_input.lower() in ["/clear", "/new", "/reset"]:
                clear_session_history()
                raw_history = []
                chat = client.chats.create(
                    model="gemini-3.5-flash",
                    config=types.GenerateContentConfig(
                        system_instruction=build_system_instruction(),
                    )
                )
                print("[Jarvis]: ✨ Ξεκίνησε νέα καθαρή συνομιλία!")
                continue

            # Λειτουργία /paste: Επικόλληση μεγάλων κειμένων
            if user_input.lower() == "/paste":
                print("\n--- 📋 PASTE MODE (Επικόλλησε το κείμενό σου. Γράψε '/send' σε νέα γραμμή όταν τελειώσεις) ---")
                lines = []
                while True:
                    line = input()
                    if line.strip() == "/send":
                        break
                    lines.append(line)
                user_input = "\n".join(lines).strip()
                if not user_input:
                    print("[Jarvis]: ⚠️ Το κείμενο ήταν άδειο.")
                    continue
                print(f"[Jarvis]: ✅ Παραλήφθηκε κείμενο {len(user_input)} χαρακτήρων.")

            # Λειτουργία /location: Έλεγχος τοποθεσίας iPhone
            if user_input.lower() in ["/location", "location", "τοποθεσια"]:
                print("[Jarvis]: 📡 Ανάκτηση τοποθεσίας από το Apple iCloud...")
                loc = get_iphone_location(force_refresh=True)
                if loc:
                    loc_desc = loc.get("full_address") or f"{loc.get('area')}, {loc.get('city')}, {loc.get('country')}"
                    print(f"[Jarvis]: 📍 Τοποθεσία iPhone: {loc_desc}")
                    print(f"         (Συντεταγμένες: Lat {loc.get('latitude')}, Lon {loc.get('longitude')})")
                else:
                    print("[Jarvis]: Δεν ήταν δυνατή η ανάκτηση τοποθεσίας. Βεβαιώσου ότι έχεις ορίσει το APPLE_ID και APPLE_PASSWORD στο .env.")
                continue
            
            # Λειτουργία /remember: Αποθήκευση στη μνήμη ChromaDB
            if user_input.startswith("/remember"):
                memory_text = user_input[len("/remember"):].strip()
                if not memory_text:
                    print("[Jarvis]: Παρακαλώ δώσε το κείμενο που θέλεις να θυμάμαι. Παράδειγμα: /remember Το αγαπημένο μου χρώμα είναι το μπλε")
                else:
                    mem_id = save_memory(memory_text)
                    print(f"[Jarvis]: 🧠 Αποθηκεύτηκε στη μνήμη μου! (ID: {mem_id})")
                    print(f"         \"{memory_text}\"")
                continue
            
            # Ενημέρωση των οδηγιών συστήματος
            system_instruction = build_system_instruction(user_input)
            
            # Αυτόματη ανίχνευση και φόρτωση αρχείων TXT/PDF/Εικόνων
            detected_paths = detect_file_paths(user_input)
            message_parts = []
            context_text = ""
            
            for path in detected_paths:
                if os.path.isdir(path):
                    print(f"[Jarvis]: 📂 Αυτόματη ανάγνωση φακέλου: '{path}'")
                    try:
                        items = os.listdir(path)
                        items_str = "\n".join(items) if items else "Ο φάκελος είναι άδειος."
                        context_text += f"\n\n[ΠΕΡΙΕΧΟΜΕΝΑ ΦΑΚΕΛΟΥ '{path}']:\n{items_str}\n"
                    except Exception as e:
                        print(f"[Jarvis]: ❌ Σφάλμα ανάγνωσης φακέλου: {e}")
                elif path.lower().endswith('.pdf'):
                    print(f"[Jarvis]: 📄 Αυτόματη ανάγνωση PDF: '{path}'")
                    pdf_text = read_pdf_file(path)
                    context_text += f"\n\n[ΠΕΡΙΕΧΟΜΕΝΟ PDF '{path}']:\n{pdf_text}\n"
                elif path.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.bmp')):
                    print(f"[Jarvis]: 📷 Αυτόματη φόρτωση εικόνας: '{path}'")
                    try:
                        img = Image.open(path)
                        message_parts.append(img)
                    except Exception as e:
                        print(f"[Jarvis]: ❌ Σφάλμα φόρτωσης εικόνας: {e}")
                else:
                    print(f"[Jarvis]: 📂 Αυτόματη ανάγνωση αρχείου: '{path}'")
                    try:
                        with open(path, 'r', encoding='utf-8', errors='ignore') as f:
                            file_content = f.read()
                        context_text += f"\n\n[ΠΕΡΙΕΧΟΜΕΝΟ ΑΡΧΕΙΟΥ '{path}']:\n{file_content}\n"
                    except Exception as e:
                        print(f"[Jarvis]: ❌ Σφάλμα ανάγνωσης αρχείου: {e}")
            
            # Αν βρέθηκε περιεχόμενο αρχείων, το προσθέτουμε στο prompt
            final_prompt = user_input
            if context_text:
                final_prompt = f"{context_text}\n\nΟδηγία/Ερώτηση χρήστη: {user_input}"
                
            message_parts.insert(0, final_prompt)
            
            # Αποστολή μηνύματος στο Chat Session με ζωντανό status σκέψης
            response = None
            max_retries = 3
            for attempt in range(max_retries):
                try:
                    with console.status("[bold #FFF275]⠋ Ο Jarvis επεξεργάζεται την απάντηση...[/]", spinner="dots"):
                        response = chat.send_message(
                            message_parts,
                            config=types.GenerateContentConfig(
                                system_instruction=system_instruction,
                            )
                        )
                    break
                except Exception as api_err:
                    err_str = str(api_err)
                    if ("503" in err_str or "UNAVAILABLE" in err_str or "429" in err_str) and attempt < max_retries - 1:
                        wait_match = re.search(r'retry in ([0-9\.]+)s', err_str)
                        if wait_match:
                            wait_time = int(float(wait_match.group(1))) + 1
                        else:
                            wait_time = 5 * (attempt + 1)
                        console.print(f"\n[dim yellow]⚡ Προσωρινός φόρτος στους servers της Google. Αυτόματη αναμονή και επανάληψη σε {wait_time}s...[/]")
                        time.sleep(wait_time)
                    else:
                        raise api_err
            
            # Εκτύπωση της απάντησης του Jarvis σε όμορφο πλαίσιο Panel με Markdown
            if response and response.text:
                md = Markdown(response.text)
                console.print(Panel(md, title="[bold #FFF275]Jarvis[/]", border_style="#FFF275", padding=(1, 2)))
                
                raw_history.append({"role": "user", "parts": [user_input]})
                raw_history.append({"role": "model", "parts": [response.text]})
                save_session_history(raw_history)

                # Διατήρηση του ενεργού in-memory context κάτω από 30 μηνύματα για αποφυγή 429 σε μακρές συνεδρίες
                try:
                    active_hist = chat.get_history()
                    if len(active_hist) > 30:
                        chat = client.chats.create(
                            model="gemini-3.5-flash",
                            history=active_hist[-30:],
                            config=types.GenerateContentConfig(
                                system_instruction=system_instruction,
                            )
                        )
                except Exception:
                    pass
            
        except KeyboardInterrupt:
            console.print(Panel("[bold #FFF275]Τερματισμός λειτουργίας. Είμαι πάντα στη διάθεσή σου.[/]", border_style="#FFF275"))
            break
        except Exception as e:
            console.print(f"\n[bold red]Σφάλμα:[/] {e}")

if __name__ == "__main__":
    main()
