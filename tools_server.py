"""Read-only stdio MCP. Credentials are process configuration, never model arguments."""
import os
from datetime import date
import httpx
from mcp.server.fastmcp import FastMCP
from pydantic import PositiveInt
server=FastMCP('ProcureMind')

def read(path,**params):
    user=os.getenv('PM_TOOL_USER')
    auth=(user,os.environ['PM_TOOL_PASSWORD']) if user else None
    with httpx.Client(base_url='http://127.0.0.1:8117',timeout=15,trust_env=False,auth=auth) as client:
        response=client.get(path,params=params)
        if response.status_code!=200:raise ValueError('Record unavailable or unauthorized')
        return response.json()

@server.tool()
def get_matching_results(case:PositiveInt)->dict:
    """Get signed differences, workflow steps and source citations for an authorized case."""
    return read(f'/facts/{case}')

@server.tool()
def search_procurement_policies(query:str,effective_date:date)->list:
    """Find fictional purchasing clauses in force on an ISO date."""
    return read('/policies',q=query,asof=effective_date.isoformat())

@server.tool()
def get_model_evaluation()->list:
    """Read measured pilot metrics and omit case-level predictions."""
    return [{k:r[k] for k in ('name','f1','critical','p50','p95')} for r in read('/results.json')['runs']]

if __name__=='__main__':server.run(transport='stdio')
