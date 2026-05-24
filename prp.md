Hier ist die komplette finale PRP – alles in einem Block:

# PRP: LLM Evaluation Pipeline

## Ziel  
Baue eine modulare Eval-Pipeline, die LLM-Outputs automatisch auf  
Qualität, Konsistenz und Business Value bewertet. Zwei Eval-Modi:  
1. LLM-as-Judge (kein Golden Dataset nötig)  
2. Golden Dataset Pipeline (deterministisch, reproduzierbar)

---

## Kontext & Motivation  
Kunden von Blockbrain nutzen zunehmend LLM-Workflows – aber es gibt  
keine systematische Möglichkeit nachzuweisen, dass Outputs korrekt,  
konsistent und wertvoll sind.

Dieses Tool ist ein **Quality Gate**: Es macht Output-Qualität messbar,  
schafft Kundenvertrauen und öffnet die Tür für weitere Workflow-Ausbauten.

Ziel ist kein Cost-Cutting – sondern **nachweisbarer Business Value**  
der Kunden motiviert mehr zu investieren und mehr zu automatisieren.

---

## Blockbrain Platform Integration

### Kontext  
Die Eval-Pipeline ist kein standalone Tool – sie dockt an die  
bestehende Blockbrain Cortex-Infrastruktur an.

### Cortex (Blockbrain Runtime)  
- Cortex = conversational runtime + orchestration layer  
- Verwaltet Bots (Agent Configs) + Conversations (= Data Rooms)  
- Jeder Kundenworkflow läuft als Conversation im Cortex

### Integration Point  

Kunde triggert Workflow
↓
Cortex führt Bot/Conversation aus
↓
[HOOK] Eval-Pipeline fängt Input + Output ab
↓
POST /cortex/conversation/{convo_id} → Eval läuft
↓
EvalResult wird gespeichert / geloggt

### Was der Agent für die Implementierung braucht  
→ Blockbrain API Doku direkt in Claude Code laden:  
    - Auth / API Keys  
    - Conversation Endpoints (GET Output, POST Hook)  
    - Data Room Struktur  
    - Response Formate

---

## Core Requirements

### Input  
- `prompt: str` – der originale User-Prompt  
- `output: str` – der LLM-Output der bewertet werden soll  
- `model: str` – verwendetes Modell (z.B. gpt-4o, claude-3-5-sonnet)  
- `mode: "judge" | "golden"` – Eval-Modus  
- `golden_dataset?: list[{input, expected_output}]` – nur für golden mode  
- `eval_criteria?: list[str]` – optionale Custom-Kriterien für Judge

### Output (EvalResult)  
```json  
{  
  "mode": "judge | golden",  
  "score": 0.0–1.0,  
  "passed": true | false,  
  "dimensions": {  
    "accuracy": 0.0–1.0,  
    "consistency": 0.0–1.0,  
    "task_success": 0.0–1.0,  
    "hallucination_risk": "low | medium | high"  
  },  
  "reasoning": "string – Begründung des Judges",  
  "token_usage": { "prompt": int, "completion": int, "total": int },  
  "cost_usd": float,  
  "model": "string",  
  "timestamp": "ISO8601"  
}  


Contracts (C-DAD – erst definieren, dann bauen)
Datenmodell
@dataclass  
class EvalInput:  
    prompt: str  
    output: str  
    model: str  
    mode: Literal["judge", "golden"]  
    golden_dataset: list[GoldenCase] | None = None  
    eval_criteria: list[str] | None = None

@dataclass  
class GoldenCase:  
    input: str  
    expected_output: str

@dataclass  
class EvalResult:  
    mode: str  
    score: float          # 0.0 – 1.0  
    passed: bool          # score &gt;= threshold (default 0.7)  
    dimensions: EvalDimensions  
    reasoning: str  
    token_usage: TokenUsage  
    cost_usd: float  
    model: str  
    timestamp: str  

Modul-Struktur
llm_eval/  
├── __init__.py  
├── runner.py          # Haupt-Entrypoint: run_eval(input: EvalInput) → EvalResult  
├── judge.py           # LLM-as-Judge Logik  
├── golden.py          # Golden Dataset Vergleich  
├── metrics.py         # Similarity, Exact Match, Hallucination Score  
├── cost.py            # Token → Cost Kalkulation (pro Model)  
├── cortex.py          # Blockbrain Cortex API Integration  
├── report.py          # Markdown + JSON Report Generator  
└── tests/  
    ├── test_judge.py  
    ├── test_golden.py  
    ├── test_metrics.py  
    ├── test_cortex.py  
    └── fixtures/  
        └── sample_golden_dataset.json  


Eval-Logik
Modus 1: LLM-as-Judge
Input + Output + Criteria  
        ↓  
  Judge-Prompt (System: strenger Evaluator)  
        ↓  
  Claude bewertet: Accuracy, Hallucination, Task Success  
        ↓  
  Strukturierter JSON-Output → EvalResult  

Judge-System-Prompt Template:
Du bist ein strenger LLM-Output-Evaluator.  
Bewerte den folgenden Output anhand dieser Kriterien: {criteria}

Gib deine Bewertung als JSON zurück:  
{  
  "accuracy": 0.0-1.0,  
  "task_success": 0.0-1.0,  
  "hallucination_risk": "low|medium|high",  
  "reasoning": "string"  
}

Sei kritisch. Bevorzuge Korrektheit über Kohärenz.  

Modus 2: Golden Dataset
Für jeden GoldenCase:  
    1. Exact Match Check → 1.0 wenn identisch  
    2. Cosine Similarity (sentence-transformers) → 0.0–1.0  
    3. LLM-Judge für Edge Cases (score &lt; 0.6)  
    
Aggregierter Score = Durchschnitt aller Cases  


TDD – Tests zuerst
Vor jeder Implementierung müssen diese Tests grün sein:
# test_judge.py  
def test_judge_returns_valid_eval_result():  
    ...

def test_judge_detects_hallucination():  
    ...

def test_judge_scores_perfect_output_above_threshold():  
    ...

# test_golden.py  
def test_exact_match_scores_1():  
    ...

def test_similar_output_scores_above_threshold():  
    ...

def test_wrong_output_fails():  
    ...

# test_metrics.py  
def test_cosine_similarity_range():  
    ...

def test_cost_calculation_gpt4o():  
    ...

# test_cortex.py  
def test_cortex_fetch_conversation_output():  
    ...

def test_cortex_eval_hook_posts_result():  
    ...  


Klärungsfragen (Sokratisches Tor)
Vor dem Coding-Start MUSS der Agent diese Fragen stellen:

Welches LLM soll als Judge verwendet werden? (Claude / GPT-4o / lokal?)
Welche Similarity-Library? (sentence-transformers, openai-embeddings, oder simpel difflib?)
Wie wird die Pipeline aufgerufen? (Python-Library, CLI, REST-API?)
Wo werden Reports gespeichert? (Datei, stdout, DB?)
Welcher Score-Threshold gilt als "passed"? (Default: 0.7)
Wie wird der Cortex-Eval-Hook getriggert?

Manuell (Nutzer übergibt convo_id)?
Automatisch nach jedem Cortex-Run (Webhook)?
Batch (alle Conversations eines Tages)?




Out of Scope (MVP)

Kein UI / Dashboard
Kein automatisches Modell-Switching
Kein Multi-Turn / Conversation Eval
Kein Auth / Multi-Tenant


Erfolgskriterien

[ ]  run_eval() gibt validen EvalResult zurück für beide Modi
[ ]  Cortex-Integration fetcht echte Conversation-Outputs
[ ]  Alle Tests grün (inkl. test_cortex.py)
[ ]  Report wird als Markdown + JSON gespeichert
[ ]  Cost-Berechnung korrekt für mind. 3 Modelle (gpt-4o, gpt-4o-mini, claude-3-5-sonnet)
[ ]  Halluzinations-Flag funktioniert zuverlässig auf Test-Cases


---

## Startprompt für Claude Code


Lade folgende Dokumente:

.claude/skills/fde-workflow.md
.claude/PRPs/llm-eval-pipeline.md
[Blockbrain API Doku]

Starte Phase A: Stelle mir ALLE Klärungsfragen aus dem
Sokratischen Tor (inkl. Frage 6 zur Blockbrain-Integration)
bevor du irgendeinen Code schreibst.

---
