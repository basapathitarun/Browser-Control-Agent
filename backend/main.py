"""
Main FastAPI application for Browser Control Agent
"""
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import asyncio
import json
import logging
from typing import Optional, Dict, Any
from datetime import datetime

from backend.agent.orchestrator import AgentOrchestrator
from backend.agent.conversation import ConversationManager
from backend.browser.controller import BrowserController
import logging

app = FastAPI(title="Browser Control Agent API")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Store active connections
active_connections: Dict[str, WebSocket] = {}
orchestrators: Dict[str, AgentOrchestrator] = {}


class ChatMessage(BaseModel):
    message: str
    session_id: str


@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    logging.info("Starting Browser Control Agent API")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    logging.info("Shutting down Browser Control Agent API")
    # Clean up all browser instances
    for session_id, orchestrator in orchestrators.items():
        try:
            await orchestrator.cleanup()
        except Exception as e:
            logging.error(f"Error cleaning up session {session_id}: {e}")


@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "status": "running",
        "service": "Browser Control Agent",
        "timestamp": datetime.now().isoformat()
    }


@app.get("/health")
async def health_check():
    """Detailed health check"""
    return {
        "status": "healthy",
        "active_sessions": len(active_connections),
        "timestamp": datetime.now().isoformat()
    }


@app.websocket("/ws/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str):
    """
    WebSocket endpoint for real-time communication with the agent
    """
    await websocket.accept()
    active_connections[session_id] = websocket
    
    logging.info(f"WebSocket connection established for session: {session_id}")
    
    try:
        # Initialize orchestrator for this session
        conversation_manager = ConversationManager(session_id)
        browser_controller = BrowserController()
        orchestrator = AgentOrchestrator(
            conversation_manager=conversation_manager,
            browser_controller=browser_controller
        )
        orchestrators[session_id] = orchestrator
        
        # Send welcome message
        await websocket.send_json({
            "type": "system",
            "content": "Connected to Browser Control Agent. How can I help you today?",
            "timestamp": datetime.now().isoformat()
        })
        
        # Listen for messages
        while True:
            # Receive message from client
            data = await websocket.receive_text()
            message_data = json.loads(data)
            user_message = message_data.get("message", "")
            
            logging.info(f"Received message from {session_id}: {user_message}")
            
            # Echo user message
            await websocket.send_json({
                "type": "user",
                "content": user_message,
                "timestamp": datetime.now().isoformat()
            })
            
            # Process message with orchestrator
            async for event in orchestrator.process_message(user_message):
                # Stream events to client
                await websocket.send_json(event)
                
    except WebSocketDisconnect:
        logging.info(f"WebSocket disconnected for session: {session_id}")
    except Exception as e:
        logging.error(f"Error in WebSocket connection {session_id}: {e}", exc_info=True)
        try:
            await websocket.send_json({
                "type": "error",
                "content": f"An error occurred: {str(e)}",
                "timestamp": datetime.now().isoformat()
            })
        except:
            pass
    finally:
        # Cleanup
        if session_id in active_connections:
            del active_connections[session_id]
        if session_id in orchestrators:
            try:
                await orchestrators[session_id].cleanup()
            except:
                pass
            del orchestrators[session_id]
        logging.info(f"Cleaned up session: {session_id}")


@app.post("/chat")
async def chat_endpoint(message: ChatMessage):
    """
    REST endpoint for chat (alternative to WebSocket)
    """
    session_id = message.session_id
    user_message = message.message
    
    logging.info(f"REST chat message from {session_id}: {user_message}")
    
    try:
        # Initialize or get orchestrator
        if session_id not in orchestrators:
            conversation_manager = ConversationManager(session_id)
            browser_controller = BrowserController()
            orchestrator = AgentOrchestrator(
                conversation_manager=conversation_manager,
                browser_controller=browser_controller
            )
            orchestrators[session_id] = orchestrator
        else:
            orchestrator = orchestrators[session_id]
        
        # Collect all events
        events = []
        async for event in orchestrator.process_message(user_message):
            events.append(event)
        
        return {
            "session_id": session_id,
            "events": events,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logging.error(f"Error processing chat message: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

@app.websocket("/ws/test")
async def websocket_test(ws: WebSocket):
    await ws.accept()
    await ws.send_json({"type": "system", "content": "WS test connected"})
    try:
        while True:
            msg = await ws.receive_text()
            await ws.send_json({"type": "echo", "content": msg})
    except:
        pass


@app.delete("/session/{session_id}")
async def delete_session(session_id: str):
    """
    Delete a session and cleanup resources
    """
    if session_id in orchestrators:
        try:
            await orchestrators[session_id].cleanup()
            del orchestrators[session_id]
            logging.info(f"Deleted session: {session_id}")
            return {"status": "success", "message": f"Session {session_id} deleted"}
        except Exception as e:
            logging.error(f"Error deleting session {session_id}: {e}")
            raise HTTPException(status_code=500, detail=str(e))
    else:
        raise HTTPException(status_code=404, detail=f"Session {session_id} not found")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )