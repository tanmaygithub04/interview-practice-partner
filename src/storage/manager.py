"""
Storage manager - handles saving and loading interview sessions
"""
import json
import os
from datetime import datetime
from typing import Dict, List, Optional
from src.config import Config


class StorageManager:
    """Manages interview session persistence"""
    
    def __init__(self):
        """Initialize storage manager"""
        # Ensure data directory exists
        os.makedirs(Config.INTERVIEWS_DIR, exist_ok=True)
    
    def save_interview(self, session_data: Dict) -> str:
        """
        Save interview session to JSON file
        
        Args:
            session_data: Complete session data including conversation and feedback
            
        Returns:
            Path to saved file
        """
        session_id = session_data.get("session_id", datetime.now().strftime("%Y%m%d_%H%M%S"))
        role = session_data.get("role", "unknown")
        
        # Create filename
        filename = f"{session_id}_{role}.json"
        filepath = os.path.join(Config.INTERVIEWS_DIR, filename)
        
        # Add metadata
        session_data["saved_at"] = datetime.now().isoformat()
        
        # Save to file
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(session_data, f, indent=2, ensure_ascii=False)
        
        return filepath
    
    def load_interview(self, session_id: str) -> Optional[Dict]:
        """
        Load interview session by ID
        
        Args:
            session_id: Session identifier
            
        Returns:
            Session data dictionary or None if not found
        """
        # Find file matching session ID
        for filename in os.listdir(Config.INTERVIEWS_DIR):
            if filename.startswith(session_id) and filename.endswith('.json'):
                filepath = os.path.join(Config.INTERVIEWS_DIR, filename)
                with open(filepath, 'r', encoding='utf-8') as f:
                    return json.load(f)
        
        return None
    
    def list_interviews(self, limit: int = 50) -> List[Dict]:
        """
        List all saved interviews (most recent first)
        
        Args:
            limit: Maximum number of interviews to return
            
        Returns:
            List of interview summaries
        """
        interviews = []
        
        try:
            files = os.listdir(Config.INTERVIEWS_DIR)
            json_files = [f for f in files if f.endswith('.json')]
            
            # Sort by modification time (most recent first)
            json_files.sort(
                key=lambda x: os.path.getmtime(os.path.join(Config.INTERVIEWS_DIR, x)),
                reverse=True
            )
            
            for filename in json_files[:limit]:
                filepath = os.path.join(Config.INTERVIEWS_DIR, filename)
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                        
                        # Create summary
                        summary = {
                            "session_id": data.get("session_id"),
                            "role": data.get("role"),
                            "timestamp": data.get("timestamp_start"),
                            "duration_seconds": data.get("duration_seconds", 0),
                            "overall_score": data.get("feedback", {}).get("overall_score", 0),
                            "question_count": len([m for m in data.get("messages", []) if m.get("role") == "interviewer"]),
                            "filename": filename
                        }
                        interviews.append(summary)
                except Exception as e:
                    print(f"Error loading {filename}: {e}")
                    continue
        
        except Exception as e:
            print(f"Error listing interviews: {e}")
        
        return interviews
    
    def delete_interview(self, session_id: str) -> bool:
        """
        Delete an interview session
        
        Args:
            session_id: Session identifier
            
        Returns:
            True if deleted successfully
        """
        for filename in os.listdir(Config.INTERVIEWS_DIR):
            if filename.startswith(session_id) and filename.endswith('.json'):
                filepath = os.path.join(Config.INTERVIEWS_DIR, filename)
                try:
                    os.remove(filepath)
                    return True
                except Exception as e:
                    print(f"Error deleting {filename}: {e}")
                    return False
        
        return False
    
    def get_stats(self) -> Dict:
        """
        Get statistics about saved interviews
        
        Returns:
            Dictionary with statistics
        """
        interviews = self.list_interviews(limit=1000)
        
        if not interviews:
            return {
                "total_interviews": 0,
                "average_score": 0,
                "roles_distribution": {}
            }
        
        # Calculate stats
        total = len(interviews)
        avg_score = sum(i.get("overall_score", 0) for i in interviews) / total if total > 0 else 0
        
        # Role distribution
        roles = {}
        for interview in interviews:
            role = interview.get("role", "unknown")
            roles[role] = roles.get(role, 0) + 1
        
        return {
            "total_interviews": total,
            "average_score": round(avg_score, 2),
            "roles_distribution": roles,
            "latest_interview": interviews[0] if interviews else None
        }
