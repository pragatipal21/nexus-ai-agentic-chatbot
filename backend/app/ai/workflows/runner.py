from typing import List, Dict, Any

class SequentialWorkflowRunner:
    def __init__(self, name: str):
        self.name = name
        self.steps = []
        
    def add_step(self, step_name: str, executor: callable):
        self.steps.append({"name": step_name, "executor": executor})
        return self

    def run(self, initial_state: Dict[str, Any]) -> Dict[str, Any]:
        state = initial_state.copy()
        tool_traces = []
        
        for step in self.steps:
            step_name = step["name"]
            executor = step["executor"]
            
            import time
            start = time.time()
            try:
                # Pass current state to executor, expect updated state returned
                new_state = executor(state)
                state.update(new_state)
                status = "success"
            except Exception as e:
                state["error"] = str(e)
                status = "failed"
                
            duration = round(time.time() - start, 2)
            tool_traces.append({
                "tool_name": step_name,
                "duration_seconds": duration,
                "status": status
            })
            
            # Stop sequence on failure
            if status == "failed":
                break
                
        state["tool_trace"] = tool_traces
        return state
