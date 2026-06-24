import uuid
import logging
from typing import Dict, Any

logger = logging.getLogger("infrastructure.mcp_client")

class MCPEngineClient:
    """
    Simulates a Model Context Protocol (MCP) client to communicate with Azure DevOps.
    """
    def __init__(self, endpoint: str = "https://dev.azure.com/mock"):
        self.endpoint = endpoint

    async def create_work_item(self, title: str, description: str, ticket_type: str = "Bug") -> Dict[str, Any]:
        """
        Creates a work item in Azure DevOps and returns the ID and URL.
        """
        logger.info(f"MCP Client: Creating {ticket_type} -> {title}")
        
        ticket_id = f"{ticket_type.upper()}-{str(uuid.uuid4())[:6].upper()}"
        url = f"{self.endpoint}/_workitems/edit/{ticket_id}"
        
        return {
            "ticket_id": ticket_id,
            "url": url,
            "status": "Created",
            "title": title
        }
