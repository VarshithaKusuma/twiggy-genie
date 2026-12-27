
import asyncio

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client


async def main():
    url = "http://127.0.0.1:8001/mcp"

    async with streamablehttp_client(url) as (read, write, _):
        async with ClientSession(read, write) as session:

            await session.initialize()

            result = await session.list_tools()

            print("\nMCP CONNECTION: SUCCESS")
            print("\nREGISTERED TOOLS:")

            for tool in result.tools:
                print("-", tool.name)

            print("\nTotal tools:", len(result.tools))


if __name__ == "__main__":
    asyncio.run(main())
