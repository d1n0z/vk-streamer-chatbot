import asyncio
import json
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import PlainTextResponse, RedirectResponse
from loguru import logger

from src.core import managers
from src.core.config import settings
from src.core.logging import setup_logs
from src.vkbot.bot import bot as vkbot
from src.vkbot.main import main as load_vkbot

setup_logs()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await managers.init()

    load_vkbot()

    logger.info("Lifespan startup complete, entering yield")
    try:
        yield
    finally:
        logger.info("Shutdown complete")


app = FastAPI(title="VkStreamerBot", lifespan=lifespan)


@app.exception_handler(404)
async def notfound(*_, **__):
    return RedirectResponse("/")


_vk_semaphore = asyncio.Semaphore(50)
_vk_tasks: set[asyncio.Task] = set()


async def process_vk_event(data, data_type):
    async def _process_with_limit():
        global _vk_tasks_completed

        start = time.time()
        event_info = f"{data_type}"
        text = ""
        if data_type == "message_new" and "object" in data:
            msg = data.get("object", {}).get("message", {})
            text = msg.get("text", "")[:50]
            event_info = f"message_new text='{text}'"

        try:
            async with _vk_semaphore:
                await asyncio.wait_for(vkbot.process_event(data), timeout=120)
        except asyncio.TimeoutError:
            elapsed = time.time() - start
            logger.error(f"TIMEOUT after {elapsed:.2f}s: {event_info}")
            logger.error(f"Event data: {json.dumps(data, ensure_ascii=False)[:500]}")
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception(f"Failed: {event_info}")

    task = asyncio.create_task(_process_with_limit())
    _vk_tasks.add(task)
    task.add_done_callback(_vk_tasks.discard)


@app.post("/api/listener/vk")
async def vk(request: Request):
    data = await request.json()
    if (data_type := data.get("type")) is None:
        return PlainTextResponse('Error: no "type" field.')
    if data_type == "confirmation":
        return PlainTextResponse(settings.vk.callback_confirmation_code)
    if data.get("secret") != settings.vk.callback_secret:
        return PlainTextResponse('Error: wrong "secret" key.')

    await process_vk_event(data, data_type)
    return PlainTextResponse("ok")
