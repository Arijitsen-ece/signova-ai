# Technical Design Document

## 1. Problem Definition
Public signage (parking rules, transit maps) is often confusing, layered, and contextual. Users need a fast, reliable way to understand restrictions without reading blocks of dense text.

## 2. User Workflow
1. User opens the Streamlit web application.
2. User chooses to either upload a photo from their device or capture one using the built-in camera.
3. User clicks "Analyze Sign".
4. The system validates the image and requests an interpretation from Gemini Vision.
5. The resulting JSON is parsed and displayed on a clean dashboard outlining the meaning, rules, and recommended actions.

## 3. Architecture
See `architecture.md` for the visual flow. The application separates UI (`app.py`), orchestration (`analyzer.py`), and external API calls (`gemini_service.py`).

## 4. Image Pipeline
- **Library**: `Pillow`
- **Process**: File upload -> Byte conversion -> PIL Image validation -> Color mode conversion (RGBA -> RGB) -> Resizing (if exceeds reasonable token dimensions) -> Delivery to Gemini.

## 5. Gemini API Integration
- **SDK**: `google-genai` (Modern SDK).
- **Method**: Multimodal request (Image + Text instructions).
- **Structured Output**: The API is instructed to return a specific JSON schema to prevent arbitrary prose.

## 6. Prompt Engineering
The system prompt in `prompts.py` establishes the "SignaLens Visual Interpretation Engine" persona. It explicitly commands the model to:
- Rely only on visual evidence.
- Distinguish rules from exceptions.
- Provide a confidence score.
- Output strictly in JSON format.

## 7. Structured Response
The application expects a JSON payload matching the Pydantic model in `models.py`. Key fields include:
- `sign_type`
- `severity`
- `rules`
- `exceptions`
- `recommended_action`

## 8. Validation
Validation is performed via Pydantic. If Gemini returns malformed JSON, the `analyzer.py` attempts basic sanitization. If validation fails, it safely catches the error and reports it to the UI without crashing.

## 9. Session State
`st.session_state` is used to persist:
- `current_analysis`: The currently viewed sign data.
- `analysis_history`: A lightweight list of previous analyses (excluding the heavy image blobs) to allow users to review past scans in the sidebar.

## 10. Error Handling
- **API Errors**: Trapped and converted to friendly UI messages.
- **Validation Errors**: Logged, with the user informed that the AI's response was unreadable.
- **Image Errors**: Detected early before API calls to save bandwidth and quota.
No Python tracebacks should ever be exposed to the user.

## 11. Security
- Secrets are managed via Streamlit secrets (`.streamlit/secrets.toml` locally, Secrets manager in the cloud).
- No API keys are hardcoded.
- Input images are not permanently stored on disk by the application.

## 12. Deployment
Ready for Streamlit Community Cloud via standard `requirements.txt`.

## 13. Limitations
- Highly dependent on lighting, angle, and camera quality.
- Cannot infer local laws not stated on the sign.

## 14. Future Improvements
- Multi-language support (translating the sign to the user's native language).
- Geolocation tagging to compare signs with local municipal databases.
