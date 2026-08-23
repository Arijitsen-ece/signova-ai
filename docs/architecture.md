# System Architecture

SignaLens AI is built on a clean, modular Python architecture leveraging Streamlit for the presentation layer and Google Gemini for the intelligence layer.

## Architecture Diagram

```mermaid
flowchart TD
    User([User]) --> StreamlitApp(app.py : Streamlit UI)
    StreamlitApp --> SessionState[(st.session_state)]
    
    subgraph Input Handling
        StreamlitApp --> |Upload / Camera| ImageProcessor(image_processor.py)
    end
    
    subgraph Analysis Pipeline
        ImageProcessor --> |Validated Image| Analyzer(analyzer.py)
        Analyzer --> |Image + Prompt| GeminiService(gemini_service.py)
        Prompts(prompts.py) --> GeminiService
        GeminiService <--> |API Call| GeminiAPI[Google Gemini Vision]
        GeminiService --> |Raw JSON Response| Analyzer
        Analyzer --> |Parsing & Validation| Models(models.py)
    end
    
    subgraph UI Rendering
        Models --> |Structured SignAnalysis| StreamlitApp
        StreamlitApp --> Dashboard[Results Dashboard]
    end
```

## Component Breakdown

1. **`app.py`**: The Streamlit entry point. Manages the UI layout, form submissions, and `st.session_state` updates.
2. **`image_processor.py`**: A utility module ensuring that images are safely loaded, within size limits, and formatted correctly (e.g., converting RGBA to RGB) before hitting the API.
3. **`analyzer.py`**: The orchestrator. It acts as the bridge between the UI and the backend services. It manages the state flow (e.g., SUCCESS, AMBIGUOUS, ERROR).
4. **`gemini_service.py`**: The dedicated AI service layer utilizing the `google-genai` SDK. It handles API requests, schema enforcement, and rate limiting/error trapping.
5. **`models.py`**: Defines the strict data structures (Pydantic) to ensure Gemini's output conforms to our application's expected schema.
6. **`prompts.py`**: Contains the complex system instructions ensuring Gemini behaves as a strict interpretation engine rather than a conversational bot.
