import os
import logging
import base64
from typing import Dict, Any

logger = logging.getLogger("infrastructure.mcp_client")

class MCPEngineClient:
    """
    Connects to Azure DevOps to create work items using the REST API.
    """
    def __init__(self):
        self.pat = os.getenv("AZURE_DEVOPS_PAT", "")
        self.org = os.getenv("AZURE_DEVOPS_ORG", "")
        self.project = os.getenv("AZURE_DEVOPS_PROJECT", "")
        
        if not all([self.pat, self.org, self.project]):
            logger.warning("Azure DevOps credentials not fully configured in .env")

    async def create_work_item(self, title: str, description: str, ticket_type: str = "Bug") -> Dict[str, Any]:
        """
        Creates a work item in Azure DevOps and returns the ID and URL.
        """
        logger.info(f"MCP Client: Creating {ticket_type} -> {title} in {self.org}/{self.project}")
        
        if not self.pat or not self.org or not self.project:
            return {
                "ticket_id": "MOCK-123",
                "url": "https://dev.azure.com/mock",
                "status": "Failed (Missing Credentials)",
                "title": title
            }

        url = f"https://dev.azure.com/{self.org}/{self.project}/_apis/wit/workitems/${ticket_type}?api-version=7.1-preview.3"
        
        # Azure DevOps PAT authentication uses Basic Auth with empty username
        auth_str = f":{self.pat}"
        b64_auth = base64.b64encode(auth_str.encode()).decode()
        
        headers = {
            "Content-Type": "application/json-patch+json",
            "Authorization": f"Basic {b64_auth}"
        }
        
        payload = [
            {
                "op": "add",
                "path": "/fields/System.Title",
                "value": title
            },
            {
                "op": "add",
                "path": "/fields/System.Description",
                "value": description
            }
        ]
        
        try:
            import httpx
            async with httpx.AsyncClient() as client:
                response = await client.post(url, headers=headers, json=payload)
                
            if response.status_code >= 400:
                logger.error(f"Azure DevOps API error: {response.status_code} - {response.text}")
                return {
                    "ticket_id": "ERROR",
                    "url": "",
                    "status": f"Failed ({response.status_code})",
                    "title": title
                }
                
            data = response.json()
            ticket_id = str(data.get("id", "UNKNOWN"))
            # Construct a user-friendly URL to view the ticket
            view_url = f"https://dev.azure.com/{self.org}/{self.project}/_workitems/edit/{ticket_id}"
            
            return {
                "ticket_id": ticket_id,
                "url": view_url,
                "status": "Created",
                "title": title
            }
        except Exception as e:
            logger.error(f"Failed to create Azure DevOps ticket: {e}")
            return {
                "ticket_id": "ERROR",
                "url": "",
                "status": "Failed (Exception)",
                "title": title
            }
