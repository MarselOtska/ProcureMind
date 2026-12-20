import asyncio,sys,httpx
from pathlib import Path
from mcp import ClientSession,StdioServerParameters,stdio_client

async def main():
    report=httpx.post('http://127.0.0.1:8117/investigate',content=Path('web/invoice.pdf').read_bytes(),timeout=60).raise_for_status().json()
    async with stdio_client(StdioServerParameters(command=sys.executable,args=['tools_server.py'])) as (read,write):
        async with ClientSession(read,write) as session:
            await session.initialize()
            names=[t.name for t in (await session.list_tools()).tools]
            assert set(names)=={'get_matching_results','search_procurement_policies','get_model_evaluation'}
            for name,args,expected in [('get_matching_results',{'case':report['id']},'2000.00'),('search_procurement_policies',{'query':'excess units','effective_date':'2026-03-01'},'4.2'),('get_model_evaluation',{},'LoRA')]:
                result=await session.call_tool(name,args)
                assert not result.isError and expected in str(result.content)
            assert (await session.call_tool('get_matching_results',{'case':-1})).isError
            print('MCP passed',names)
if __name__=='__main__':asyncio.run(main())
