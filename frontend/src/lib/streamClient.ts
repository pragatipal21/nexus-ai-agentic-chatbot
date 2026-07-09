const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export async function streamChat(
    sessionId: string, 
    message: string, 
    workspaceId: string,
    token: string,
    onTrace: (trace: any) => void,
    onSources: (sources: any) => void,
    onToken: (token: string) => void
  ) {
    const response = await fetch(`${API_URL}/api/v1/sessions/${sessionId}/chat/stream`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "Authorization": `Bearer ${token}`
      },
      body: JSON.stringify({ message, workspace_id: workspaceId })
    });
  
    if (!response.body) throw new Error("No response body");
  
    const reader = response.body.getReader();
    const decoder = new TextDecoder("utf-8");
  
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
  
      const chunk = decoder.decode(value, { stream: true });
      const lines = chunk.split("\n\n");
      
      for (const line of lines) {
        if (line.startsWith("data: ")) {
          const dataStr = line.replace("data: ", "");
          try {
            const data = JSON.parse(dataStr);
            if (data.type === "tool_trace") onTrace(data.trace);
            if (data.type === "sources") onSources(data.sources);
            if (data.type === "token") onToken(data.text);
            if (data.type === "done") return;
          } catch (e) {
            console.error("SSE Parse error:", e);
          }
        }
      }
    }
  }
