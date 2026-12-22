import asyncio

MAX_DOWNLOADS = 5


async def download_all(client, urls):
    slots = asyncio.Semaphore(MAX_DOWNLOADS)

    async def download(url):
        async with slots:
            response = await client.get(url)
            response.raise_for_status()
            return response.content

    return await asyncio.gather(*(download(url) for url in urls))
