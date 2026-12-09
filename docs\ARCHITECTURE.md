# JARVIS Architecture Details

## System Design & Principles

JARVIS is built as a highly decoupled, modular assistant application specifically tailored for Windows.

### Key Architectural Tenets

1. **Local First & No API Key Lock-In**:
   - Primary AI processing is powered by Ollama running local models (e.g. `llama3.2`, `qwen2.5`, `mistral`).
   - The provider layer (`backend/app/llm/base.py`) defines a standard `BaseLLMProvider` contract, enabling replacement with alternative local or cloud providers if needed without modifying agent core logic.

2. **Decoupled Architecture**:
   - Modules do not import concrete implementation classes directly; they interact through base abstract contracts (`ABC`).
   - For example, the `Agent` depends on `BaseLLMProvider` and `BaseToolRegistry`, not on Ollama or specific tool implementations.

3. **Strict Permission Gating**:
   - Every executable tool defines a `PermissionLevel` (`SAFE`, `CONFIRM_REQUIRED`, `DANGEROUS`).
   - The `PermissionPolicy` module (`backend/app/security/permissions.py`) sits directly between planning and tool execution.

4. **Multi-Step ReAct Loop**:
   - The orchestrator maintains an execution state `AgentState`.
   - Iteration loop:
     1. Analyze goal & memory context.
     2. Formulate execution plan.
     3. Select target tool with typed arguments.
     4. Request permission authorization.
     5. Execute tool & observe result.
     6. Verify if goal is achieved or re-plan remaining steps.

5. **Asynchronous I/O**:
   - FastAPI REST & WebSocket endpoints communicate asynchronously with the agent loop.
   - Long-running multi-step tasks stream step observations and confirmation prompts to the UI via WebSockets.
