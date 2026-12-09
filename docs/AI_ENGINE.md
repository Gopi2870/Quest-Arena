# QuestArena AI Intelligence Engine

## Architecture
QuestArena's AI subsystem (`backend/app/services/ai_service.py`, `backend/app/services/ml_intelligence.py`, `backend/app/api/v1/ai.py`, `backend/app/api/v1/ai_advanced.py`) operates with configurable provider abstractions (`AI_PROVIDER=heuristic | openai | gemini`).

## Capabilities
- **AI Mentor**: Conversational threads (`ai_conversations`, `ai_messages`) providing context-aware guidance.
- **Challenge & Quiz Generation**: Structured generation of coding prompts and multiple-choice questions.
- **Personalized Recommendations**: Excludes completed challenges and ranks suggestions by category affinity and difficulty progression (`ai_recommendations`).
- **ML Skill Intelligence**: Uses NumPy/scikit-learn heuristics (`skill_snapshots`) for skill-gap detection, adaptive difficulty selection, and completion probability prediction.
- **AST Code Quality Analysis**: Inspects Python submissions (`app/services/code_quality.py`) for complexity, function count, and structural feedback without trusting AI to fabricate execution scores.
- **Prompt & Request Logging**: Tracks prompt versions (`ai_prompts`) and request outcomes (`ai_logs`) with graceful fallback to local heuristics if external LLM providers are unavailable.
