import json
import re
from typing import Dict, Any, Optional
from pydantic import BaseModel, Field, ValidationError
from app.core.logger import logger
from app.llm.base import BaseLLMProvider, ChatMessage
from app.llm.factory import LLMProviderFactory
from app.tools.registry import ToolRegistry, default_tool_registry


class ToolDecision(BaseModel):
    """Decision output from Brain evaluating if a tool call is needed."""
    needs_tool: bool
    tool_name: Optional[str] = None
    tool_arguments: Dict[str, Any] = Field(default_factory=dict)
    reasoning: Optional[str] = None


class AgentBrain:
    """Decision engine determining whether a tool execution is required."""

    def __init__(self, provider: Optional[BaseLLMProvider] = None, registry: Optional[ToolRegistry] = None):
        self.provider = provider or LLMProviderFactory.get_provider()
        self.registry = registry or default_tool_registry

    async def decide(
        self, user_prompt: str, system_prompt: str, model: Optional[str] = None
    ) -> ToolDecision:
        """Evaluates prompt against registered tools.
        
        Attempts function call schema extraction first; falls back to structured intent heuristics.
        """
        tools_schema = self.registry.export_ollama_tools()

        try:
            # 1. Ollama function call schema attempt
            messages = [
                ChatMessage(role="system", content=system_prompt),
                ChatMessage(role="user", content=user_prompt)
            ]
            response = await self.provider.chat(messages=messages, tools=tools_schema, model=model)

            if response.tool_calls and len(response.tool_calls) > 0:
                call = response.tool_calls[0]
                fn = call.get("function", {})
                name = fn.get("name")
                args = fn.get("arguments", {})
                if isinstance(args, str):
                    try:
                        args = json.loads(args)
                    except Exception:
                        args = {}

                tool = self.registry.get(name) if name else None
                if tool:
                    try:
                        validated_args = tool.args_schema.model_validate(args)
                    except (ValidationError, TypeError) as validation_error:
                        logger.warning(
                            f"Ignoring invalid function call for '{name}'; using intent fallback: "
                            f"{validation_error}"
                        )
                    else:
                        clean_args = validated_args.model_dump()
                        logger.info("Brain selected tool '%s' with argument keys %s", name, sorted(clean_args))
                        return ToolDecision(
                            needs_tool=True,
                            tool_name=name,
                            tool_arguments=clean_args,
                            reasoning="Selected via validated function call schema"
                        )
        except Exception as e:
            logger.warning(f"Brain function schema evaluation fallback: {str(e)}")

        # Developer Mode & Workspace Intent Heuristics
        prompt_lower = user_prompt.lower()

        if "inspect the latest error" in prompt_lower or "inspect error" in prompt_lower or "check error log" in prompt_lower:
            return ToolDecision(needs_tool=True, tool_name="read_terminal_output", tool_arguments={"server_identifier": "ACINA Backend", "max_lines": 50})

        if "start acina" in prompt_lower or "start project" in prompt_lower or prompt_lower.startswith("start ") and ("acina" in prompt_lower or "jarvis" in prompt_lower):
            target_ws = "ACINA" if "acina" in prompt_lower else "JARVIS"
            return ToolDecision(needs_tool=True, tool_name="start_dev_server", tool_arguments={"server_name": f"{target_ws} Backend", "command": "python main.py", "port": 8000})

        if "check whether" in prompt_lower and ("backend" in prompt_lower or "server" in prompt_lower):
            return ToolDecision(needs_tool=True, tool_name="inspect_ports", tool_arguments={"ports": [8000, 5000]})

        if "check the frontend" in prompt_lower or "check frontend" in prompt_lower:
            return ToolDecision(needs_tool=True, tool_name="inspect_ports", tool_arguments={"ports": [3000, 5173]})

        if prompt_lower.startswith("open acina") or "open workspace" in prompt_lower or "open project" in prompt_lower:
            return ToolDecision(needs_tool=True, tool_name="inspect_git_status", tool_arguments={})

        # Vision & Computer Screen Inspection Heuristics
        if "take a screenshot" in prompt_lower or "capture screenshot" in prompt_lower or prompt_lower.strip() in ("screenshot", "take screenshot"):
            return ToolDecision(needs_tool=True, tool_name="take_screenshot", tool_arguments={})

        if any(k in prompt_lower for k in ("what is on my screen", "what's on my screen", "explain this error", "what does this webpage show", "inspect screen", "look at my screen", "analyze screen")):
            return ToolDecision(needs_tool=True, tool_name="analyze_screen", tool_arguments={"prompt": user_prompt})


        # Persistent Memory Intent Heuristics
        if prompt_lower.startswith("remember that") or "remember " in prompt_lower or "save to memory" in prompt_lower:
            fact_text = re.sub(r"^(jarvis,?\s*)?(remember that|remember|save to memory)\s*", "", user_prompt, flags=re.IGNORECASE).strip(". ")
            if fact_text:
                cat = "preference" if "prefer" in fact_text.lower() or "like" in fact_text.lower() else "fact"
                return ToolDecision(needs_tool=True, tool_name="remember_fact", tool_arguments={"fact": fact_text, "category": cat})

        if "what do you remember" in prompt_lower or "show memories" in prompt_lower or "list memories" in prompt_lower:
            return ToolDecision(needs_tool=True, tool_name="query_memory", tool_arguments={})

        if prompt_lower.startswith("forget that") or "forget memory" in prompt_lower or "delete memory" in prompt_lower:
            search_term = re.sub(r"^(jarvis,?\s*)?(forget that|forget memory|forget|delete memory)\s*", "", user_prompt, flags=re.IGNORECASE).strip(". ")
            return ToolDecision(needs_tool=True, tool_name="forget_fact", tool_arguments={"search_term": search_term if search_term else None})

        # Personal Assistant Intent Heuristics
        if "remind me" in prompt_lower or prompt_lower.startswith("set reminder") or "create reminder" in prompt_lower:
            m = re.search(r"remind me\s+(at|in)?\s*([0-9a-zA-Z:\s]+?)\s+to\s+(.+)", user_prompt, re.IGNORECASE)
            if m:
                target_time = m.group(2).strip()
                rem_text = m.group(3).strip(". ")
                return ToolDecision(needs_tool=True, tool_name="create_reminder", tool_arguments={"text": rem_text, "remind_at": target_time})
            rem_text = re.sub(r"^(jarvis,?\s*)?(remind me to|remind me|set reminder|create reminder)\s*", "", user_prompt, flags=re.IGNORECASE).strip(". ")
            return ToolDecision(needs_tool=True, tool_name="create_reminder", tool_arguments={"text": rem_text, "remind_at": "8 PM"})

        if "set a" in prompt_lower and "timer" in prompt_lower or "set timer" in prompt_lower:
            m = re.search(r"(\d+)\s*(minute|min|second|sec)", prompt_lower)
            if m:
                val = int(m.group(1))
                unit = m.group(2)
                mins = val if "min" in unit else None
                secs = val if "sec" in unit else None
                return ToolDecision(needs_tool=True, tool_name="set_timer", tool_arguments={"duration_minutes": mins, "duration_seconds": secs, "label": "Timer"})
            return ToolDecision(needs_tool=True, tool_name="set_timer", tool_arguments={"duration_minutes": 10, "label": "Timer"})

        if prompt_lower.startswith("create a note") or prompt_lower.startswith("create note") or "save note" in prompt_lower or "note saying" in prompt_lower:
            note_content = re.sub(r"^(jarvis,?\s*)?(create a note saying|create a note|create note|save note)\s*", "", user_prompt, flags=re.IGNORECASE).strip('". ')
            title = note_content[:25] + "..." if len(note_content) > 25 else (note_content or "Quick Note")
            return ToolDecision(needs_tool=True, tool_name="create_note", tool_arguments={"title": title, "content": note_content or title})

        if "what are my tasks" in prompt_lower or "show my tasks" in prompt_lower or "list my tasks" in prompt_lower or "tasks today" in prompt_lower:
            return ToolDecision(needs_tool=True, tool_name="list_tasks", tool_arguments={})

        if "daily briefing" in prompt_lower or "give me my briefing" in prompt_lower or "morning briefing" in prompt_lower:
            return ToolDecision(needs_tool=True, tool_name="get_daily_briefing", tool_arguments={})



        # Browser Automation Intent Heuristics (Evaluated prior to generic application opening)
        if any(w in prompt_lower for w in ["website", "site", "url", "http:", "https:", "www."]):
            m = re.search(r"(open|navigate|go to)\s+(this\s+)?(website|site|url|page)\s*(called|named)?\s*(.+)?", prompt_lower, re.IGNORECASE)
            if m and m.group(5):
                target = m.group(5).strip(". ")
                if target:
                    return ToolDecision(needs_tool=True, tool_name="open_browser", tool_arguments={"url": target})
            
            url_match = re.search(r"(https?://[^\s]+|[a-zA-Z0-9\-_]+\.[a-zA-Z]{2,})", user_prompt)
            if url_match:
                return ToolDecision(needs_tool=True, tool_name="navigate", tool_arguments={"url": url_match.group(1)})
            
            return ToolDecision(needs_tool=True, tool_name="open_browser", tool_arguments={"url": "https://www.google.com"})

        if "open chrome" in prompt_lower or "open browser" in prompt_lower:
            return ToolDecision(needs_tool=True, tool_name="open_browser", tool_arguments={})

        if "search for" in prompt_lower or "search web" in prompt_lower:
            search_query = re.sub(r"^(jarvis,?\s*)?(search for|search web for|search)\s*", "", prompt_lower, flags=re.IGNORECASE).strip(". ")
            if search_query and not ("file" in prompt_lower or "project" in prompt_lower):
                return ToolDecision(needs_tool=True, tool_name="search_web", tool_arguments={"query": search_query})

        if "read page" in prompt_lower or "read this page" in prompt_lower or "summarize this page" in prompt_lower or "read website" in prompt_lower:
            return ToolDecision(needs_tool=True, tool_name="read_page", tool_arguments={})

        if "take browser screenshot" in prompt_lower or "browser screenshot" in prompt_lower or "screenshot page" in prompt_lower:
            return ToolDecision(needs_tool=True, tool_name="take_browser_screenshot", tool_arguments={})

        # Application Management: Open
        if prompt_lower.startswith("open ") or "open application" in prompt_lower or "launch " in prompt_lower:
            app_target = re.sub(r"^(jarvis,?\s*)?(open|launch)\s*", "", prompt_lower, flags=re.IGNORECASE).strip(". ")
            if app_target:
                if app_target in ("chrome", "browser", "google chrome", "chromium"):
                    return ToolDecision(needs_tool=True, tool_name="open_browser", tool_arguments={})
                return ToolDecision(needs_tool=True, tool_name="open_application", tool_arguments={"app_name": app_target})

        # Application Management: Close
        if prompt_lower.startswith("close ") or "stop application" in prompt_lower or "terminate " in prompt_lower:
            app_target = re.sub(r"^(jarvis,?\s*)?(close|stop|terminate)\s*", "", prompt_lower, flags=re.IGNORECASE).strip(". ")
            if app_target:
                return ToolDecision(needs_tool=True, tool_name="close_application", tool_arguments={"app_name": app_target})

        # Application Management: Is Running
        if "is running" in prompt_lower or "check whether" in prompt_lower or "is open" in prompt_lower:
            m = re.search(r"(whether|if|is)\s+([a border-z0-9\s]+?)\s+(is\s+)?(running|open)", prompt_lower)
            target = m.group(2).strip() if m else "vscode"
            return ToolDecision(needs_tool=True, tool_name="is_application_running", tool_arguments={"app_name": target})

        # Terminal Commands
        if prompt_lower.startswith("run ") or "check port" in prompt_lower or "npm --version" in prompt_lower:
            cmd = re.sub(r"^(jarvis,?\s*)?run\s*", "", prompt_lower, flags=re.IGNORECASE).strip(". ")
            if "port 5000" in prompt_lower:
                cmd = "netstat -ano | findstr :5000"
            return ToolDecision(needs_tool=True, tool_name="run_terminal_command", tool_arguments={"command": cmd})

        # Folder Creation
        if "create a folder" in prompt_lower or "make folder" in prompt_lower or "mkdir" in prompt_lower:
            m = re.search(r"(called|named)\s+([a-zA-Z0-9_\-]+)", user_prompt, re.IGNORECASE)
            folder_name = m.group(2) if m else "JarvisTest"
            return ToolDecision(needs_tool=True, tool_name="create_folder", tool_arguments={"folder_path": folder_name})

        # File Creation
        if "create a file" in prompt_lower or "make file" in prompt_lower:
            m = re.search(r"(called|named)\s+([a-zA-Z0-9_\-\.]+)", user_prompt, re.IGNORECASE)
            file_name = m.group(2) if m else "test.txt"
            return ToolDecision(needs_tool=True, tool_name="create_file", tool_arguments={"file_path": file_name, "content": "Created by JARVIS"})

        # File Deletion
        if prompt_lower.startswith("delete ") or "delete file" in prompt_lower or "remove file" in prompt_lower:
            m = re.search(r"([a-zA-Z0-9_\-\.\/\\:]+)", user_prompt.replace("delete", "").replace("remove", "").replace("file", "").replace("folder", "").strip(), re.IGNORECASE)
            fpath = m.group(1).strip() if m else "JarvisTest"
            return ToolDecision(needs_tool=True, tool_name="delete_file", tool_arguments={"file_path": fpath})

        # File Reading
        if "read file" in prompt_lower or "show content of" in prompt_lower:
            m = re.search(r"(file|of)\s+([a-zA-Z0-9_\-\.\/\\:]+)", user_prompt, re.IGNORECASE)
            fpath = m.group(2) if m else "README.md"
            return ToolDecision(needs_tool=True, tool_name="read_file", tool_arguments={"file_path": fpath})

        # Downloads directory special check
        if "downloads folder" in prompt_lower:
            downloads_path = os.path.expanduser("~/Downloads")
            return ToolDecision(needs_tool=True, tool_name="list_directory", tool_arguments={"directory_path": downloads_path})


        # Default Safe Tool Mappings from Phase 4
        if any(k in prompt_lower for k in ("what time", "current time", "clock time", "what date")):
            return ToolDecision(needs_tool=True, tool_name="get_current_time", tool_arguments={})

        if any(k in prompt_lower for k in ("ram", "memory", "cpu", "operating system", "os", "system info")):
            return ToolDecision(needs_tool=True, tool_name="get_system_information", tool_arguments={})

        if any(k in prompt_lower for k in ("files in this folder", "list files", "show files", "dir contents")):
            return ToolDecision(needs_tool=True, tool_name="list_directory", tool_arguments={})

        if "search" in prompt_lower and ("file" in prompt_lower or "project" in prompt_lower or "acina" in prompt_lower):
            query = "ACINA" if "acina" in prompt_lower else user_prompt.replace("search", "").strip()
            return ToolDecision(needs_tool=True, tool_name="search_files", tool_arguments={"query": query})

        return ToolDecision(needs_tool=False, reasoning="Direct response suffice")

