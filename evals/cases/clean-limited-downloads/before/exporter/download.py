import asyncio


async def download_all(client, urls):
    async def download(url):
        response = await client.get(url)
        response.raise_for_status()
        return response.content

    return await asyncio.gather(*(download(url) for url in urls))
