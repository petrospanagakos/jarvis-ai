# 🤖 Jarvis AI — Personal CLI Assistant

> 🌐 **Language / Γλώσσα:** [🇬🇧 English](#-english) | [🇬🇷 Ελληνικά](#-ελληνικά)

---

## 🇬🇧 English

A smart, extensible personal AI assistant for **Windows**, built with Python and the **Gemini API** (`google-genai`). It combines long-term vector memory, persistent conversation history with a sliding window, local file/PDF/image reading, Windows app launching, optional iPhone location lookup via iCloud, and a modern terminal UI powered by `rich`.

### ✨ Key Features

* **🧠 Conversational AI (`gemini-3.5-flash`):** Natural conversation with automatic retry/backoff handling for transient API rate limits or server load (`429` / `503`).
* **🗂️ 3-Tier Memory Architecture:**
  1. **Persistent User Profile (`user_profile.md`):** Optional personal context file automatically loaded into system instructions on every message.
  2. **Long-Term Vector Memory (`ChromaDB`):** Semantic storage and retrieval stored locally in `./jarvis_memory` via `/remember`.
  3. **Session History (`conversations/active_session.json`):** Saves full conversation history locally while keeping a **30-message sliding window** in the active model context to stay fast and avoid token limit errors.
* **📄 Automatic Local File, PDF, Folder & Image Reading:**
  * Simply include a path in your prompt (e.g., `C:/notes/lesson.pdf` or `"C:\Users\name\image.png"`).
  * Reads text/code files, **PDFs** (`pypdf`), directory listings, and **images** (`.png`, `.jpg`, `.jpeg`, `.gif`, `.bmp` via `Pillow`) locally and sends them in a single request.
* **📋 Multi-Line Paste Mode (`/paste`):** Paste large multi-paragraph texts or code blocks without sending prematurely on `Enter`.
* **🚀 Windows App Launcher (`/open`):** Launch Windows apps directly from the chat (e.g., Spotify, Browser, VS Code, Notepad).
* **📍 iPhone Location Lookup (`/location`):** Optional Apple iCloud Find My integration (with 2FA support) and OpenStreetMap reverse geocoding for local weather or location questions.
* **🎨 Rich Terminal UI:** Rounded Markdown panels, live thinking spinner, user/assistant color separation, and Windows console blur effect support.

---

### 📦 Installation (Step-by-Step)

#### 1. Prerequisites
* **Windows 10 / 11**
* **Python 3.10+** (Python 3.12 / 3.13 recommended)
* A **Gemini API Key** from [Google AI Studio](https://aistudio.google.com/)

#### 2. Clone & Set Up Virtual Environment
Open PowerShell or Command Prompt in the project directory:

```powershell
git clone <YOUR_REPOSITORY_URL>
cd jarvis-ai

python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
```

#### 3. Configure Environment Variables (`.env`)
Copy `.env.example` to `.env`:

```powershell
copy .env.example .env
```

Open `.env` and fill in your **Gemini API Key** (and optionally your Apple credentials if you want to use `/location`):

```env
GEMINI_API_KEY=your_actual_gemini_api_key
APPLE_ID=optional_apple_id
APPLE_PASSWORD=optional_apple_password
```

> ⚠️ **Important:** `.env` is listed in `.gitignore` and must **never** be committed to GitHub.

#### 4. (Optional) Create Your Personal Profile (`user_profile.md`)
If you want Jarvis to always remember your background, projects, and preferred style:

```powershell
copy user_profile.example.md user_profile.md
```

Edit `user_profile.md` with your own details. This file is also ignored by `.gitignore` and stays strictly local.

---

### ▶️ Running Jarvis

From inside the project directory:

```powershell
.\jarvis.cmd
```
or in PowerShell:
```powershell
.\jarvis.ps1
```

*(Optional: Add the `jarvis-ai` folder to your Windows `PATH` environment variable so you can launch it from anywhere by simply typing `jarvis`.)*

---

### ⌨️ Available Commands

| Command | Description |
| :--- | :--- |
| `/remember <text>` | Saves a note permanently into `ChromaDB` vector memory. |
| `/paste` | Enters multi-line paste mode. Paste your text, then type `/send` on a new line to submit. |
| `/open <app>` | Launches a Windows application (e.g. `/open spotify`, `/open browser`, `/open vscode`, `/open notepad`). |
| `/location` | Fetches your iPhone's live location via Apple iCloud Find My. |
| `/clear` or `/new` | Deletes `conversations/active_session.json` and starts a fresh conversation. |
| `exit` or `quit` | Exits the application. |

#### File & Image Examples
* **Read a PDF:** `Summarize "C:\Users\name\Documents\notes.pdf"`
* **Analyze an Image:** `What is in this image? C:\images\diagram.png`
* **Inspect a Folder:** `What files are inside C:\projects\demo?`

---

### 📁 Project Structure

```text
jarvis-ai/
├── main.py                    # Core application, AI session, memory & Rich UI
├── jarvis.cmd                 # Launcher for Command Prompt / Windows PATH
├── jarvis.ps1                 # Launcher for PowerShell
├── requirements.txt           # Python dependencies
├── .env.example               # Environment variables template
├── user_profile.example.md    # Personal profile template
├── .gitignore                 # Excludes private data, memory & API keys
└── README.md                  # Documentation (English & Greek)
```

*(Local folders `conversations/`, `jarvis_memory/`, `my_knowledge/` and files `.env`, `user_profile.md` are created locally and protected by `.gitignore`.)*

---

### 🔒 Privacy & Security

* All API keys (`.env`), conversation logs (`conversations/`), vector memory (`jarvis_memory/`), local knowledge files (`my_knowledge/`), and your profile (`user_profile.md`) stay **strictly local** and are excluded from Git via `.gitignore`.
* Prompts and files you pass into the chat are sent to the Google Gemini API using your own key. **Avoid sending sensitive personal documents or passwords** when using a free API tier.

---

---

## 🇬🇷 Ελληνικά

Ένας έξυπνος, επεκτάσιμος προσωπικός βοηθός τεχνητής νοημοσύνης για **Windows**, χτισμένος με Python και το **Gemini API** (`google-genai`). Συνδυάζει μόνιμη διανυσματική μνήμη, αποθήκευση ιστορικού συνομιλίας με Sliding Window, ανάγνωση αρχείων/PDF/εικόνων, έλεγχο εφαρμογών Windows, προαιρετικό εντοπισμό iPhone μέσω iCloud και κομψό τερματικό UI με τη βιβλιοθήκη `rich`.

### ✨ Βασικές Δυνατότητες

* **🧠 Έξυπνη Συνομιλία (`gemini-3.5-flash`):** Φυσικός διάλογος στα Ελληνικά με αυτόματο μηχανισμό αναμονής & επανάληψης (Auto-Retry) σε περιπτώσεις προσωρινού φόρτου (`429` / `503`).
* **🗂️ Σύστημα Μνήμης 3 Επιπέδων:**
  1. **Μόνιμο Προφίλ Χρήστη (`user_profile.md`):** Προαιρετικό αρχείο ταυτότητας/στόχων που φορτώνεται αυτόματα σε κάθε μήνυμα για πλήρη εξατομίκευση.
  2. **Μακροπρόθεσμη Διανυσματική Μνήμη (`ChromaDB`):** Αποθήκευση και σημασιολογική ανάκτηση (Semantic Search) πληροφοριών μέσω `/remember`.
  3. **Αρχείο Συνεδρίας (`conversations/active_session.json`):** Αυτόματη αποθήκευση όλης της συζήτησης τοπικά και χρήση **Sliding Window (τελευταία 30 μηνύματα)** στο ενεργό context για σταθερή απόδοση χωρίς υπερβάσεις tokens.
* **📄 Άμεση Ανάγνωση Αρχείων, PDF, Φακέλων & Εικόνων:**
  * Γράψε απλώς τη διαδρομή ενός αρχείου μέσα στην ερώτησή σου (π.χ. `C:/notes/lesson.pdf` ή `"C:\Users\name\image.png"`).
  * Υποστηρίζει αρχεία κειμένου/κώδικα, **PDF** (`pypdf`), λίστες περιεχομένων φακέλων και **εικόνες** (`.png`, `.jpg`, `.jpeg`, `.gif`, `.bmp` μέσω `Pillow`) τοπικά σε 1 κλήση.
* **📋 Λειτουργία Πολλαπλών Γραμμών (`/paste`):** Επικόλληση μεγάλων κειμένων ή κώδικα πολλών παραγράφων χωρίς να κόβεται στο Enter.
* **🚀 Εκκίνηση Εφαρμογών Windows (`/open`):** Άνοιγμα εφαρμογών (π.χ. Spotify, Browser, VS Code, Notepad) απευθείας από το chat.
* **📍 Τοποθεσία iPhone (`/location`):** Προαιρετική σύνδεση με Apple iCloud Find My (με υποστήριξη 2FA) και αντίστροφη γεωκωδικοποίηση μέσω OpenStreetMap για τοπικές ερωτήσεις καιρού/θέσης.
* **🎨 Μοντέρνο Rich Terminal UI:** Πλαίσια Markdown, loading spinner, χρωματική διάκριση χρήστη/βοηθού και υποστήριξη Frosted Glass (Windows Composition Blur).

### 📦 Εγκατάσταση (Βήμα-Βήμα)

1. **Εικονικό περιβάλλον & βιβλιοθήκες:**
   ```powershell
   git clone <URL_ΤΟΥ_REPOSITORY>
   cd jarvis-ai
   python -m venv venv
   .\venv\Scripts\activate
   pip install -r requirements.txt
   ```
2. **Ρύθμιση `.env`:**
   ```powershell
   copy .env.example .env
   ```
   Πρόσθεσε το `GEMINI_API_KEY` σου (και προαιρετικά `APPLE_ID` / `APPLE_PASSWORD`).
3. **Προαιρετικό Προφίλ (`user_profile.md`):**
   ```powershell
   copy user_profile.example.md user_profile.md
   ```
4. **Εκκίνηση:**
   ```powershell
   .\jarvis.cmd
   ```

### ⌨️ Διαθέσιμες Εντολές

| Εντολή | Τι κάνει |
| :--- | :--- |
| `/remember <κείμενο>` | Αποθηκεύει μια πληροφορία μόνιμα στη βάση γνώσεων (`ChromaDB`). |
| `/paste` | Ενεργοποιεί τη λειτουργία πολλαπλών γραμμών. Γράψε `/send` σε νέα γραμμή για αποστολή. |
| `/open <app>` | Ανοίγει εφαρμογή στα Windows (π.χ. `/open spotify`, `/open browser`, `/open vscode`, `/open notepad`). |
| `/location` | Ανακτά τη ζωντανή τοποθεσία του iPhone σου μέσω iCloud Find My. |
| `/clear` ή `/new` | Διαγράφει το `conversations/active_session.json` και ξεκινάει νέα καθαρή συζήτηση. |
| `exit` ή `quit` | Τερματίζει την εφαρμογή. |
