# JARVIS Coding Conventions & Standards

## Python Backend Standards

1. **Python Version**: Python 3.11+
2. **Type Annotations**:
   - Every function and class method must include explicit type hints.
   - Use `typing` module or modern syntax (`list[str]`, `dict[str, Any]`, `Optional[int]`).
3. **Pydantic Data Models**:
   - Use Pydantic v2 for data schemas, tool argument schemas, and configuration models.
4. **Abstract Base Classes**:
   - Define contracts using `abc.ABC` and `@abc.abstractmethod`.
   - Place abstract interfaces in `base.py` files within their respective module directories (e.g., `app/llm/base.py`, `app/tools/base.py`).
5. **Error Handling**:
   - Catch specific exceptions, wrap them with context, and re-raise or log cleanly.
   - Use standard FastAPI HTTP exceptions in the API layer.
6. **Logging**:
   - Never use `print()` statements for application logging.
   - Use the centralized `logger` from `app.core.logger`.

---

## React Frontend Standards

1. **Language**: TypeScript (`.tsx` / `.ts`).
2. **Component Organization**:
   - Keep components modular, focused, and single-purpose.
   - Place reusable UI components in `src/components/`.
3. **Styling**:
   - Use Tailwind CSS utility classes.
   - Avoid inline CSS or raw `<style>` blocks.
   - Maintain dark mode aesthetic tokens in `src/index.css`.
4. **State & Realtime Communication**:
   - Use Custom Hooks (`src/hooks/`) for backend WebSocket and REST interactions.
   - Strictly type all incoming/outgoing messages in `src/types/agent.ts`.
