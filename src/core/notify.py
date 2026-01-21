import asyncio
import random
import time
from typing import Any, Dict, Iterable, List, Tuple

from src.core.config import api
from src.vkbot.utils import get_user_name

VK_API_VERSION = "5.131"


def _escape_vk_str(s: str) -> str:
    return "'" + s.replace("\\", "\\\\").replace("'", "\\'").replace("\n", "\\n") + "'"


async def build_execute_script(items: List[Tuple[int, str]]) -> str:
    parts = ["var res = [];"]
    for i, (uid, text) in enumerate(items):
        rnd = int((time.time() * 1000) % 2147483647) + random.randint(0, 100000) + i
        msg = _escape_vk_str(text)
        try:
            parts.append(
                f"res.push(API.messages.send({{user_id: {uid}, message: {msg.format(username=await get_user_name(uid))}, random_id: {rnd}}}));"
            )
            await asyncio.sleep(0.4)
        except Exception:
            pass
    parts.append("return res;")
    return "\n".join(parts)


async def mass_send_execute(
    user_ids: Iterable[int],
    message_text: str,
    batch_size: int = 20,
    retries: int = 2,
    backoff: float = 0.5,
) -> Dict[int, Tuple[str, Any]]:
    items_all = [(int(uid), message_text) for uid in user_ids]
    results: Dict[int, Tuple[str, Any]] = {}

    for i in range(0, len(items_all), batch_size):
        batch = items_all[i : i + batch_size]
        code = await build_execute_script(batch)

        attempt = 0
        while attempt <= retries:
            try:
                resp = await api.request(
                    "execute", data={"code": code}, version=VK_API_VERSION
                )
            except Exception as exc:
                if attempt < retries:
                    await asyncio.sleep(backoff * (2**attempt))
                    attempt += 1
                    continue
                else:
                    for uid, _ in batch:
                        results[uid] = ("failed_temp", str(exc))
                    break

            if "response" in resp:
                resp_arr = resp["response"]
                for (uid, _), val in zip(batch, resp_arr):
                    if val is False or val is None:
                        results[uid] = ("failed_temp", "false_response")
                    else:
                        results[uid] = ("delivered", val)
                if len(resp_arr) < len(batch):
                    for uid, _ in batch[len(resp_arr) :]:
                        results[uid] = ("failed_temp", "missing_in_response")
                break

            if "error" in resp:
                err = resp["error"]
                code_str = str(err.get("error_code", ""))
                if code_str in {"6", "9", "10", "29", "36"} and attempt < retries:
                    await asyncio.sleep(backoff * (2**attempt))
                    attempt += 1
                    continue
                else:
                    reason = f"execute_error {code_str} {err.get('error_msg')}"
                    for uid, _ in batch:
                        results[uid] = ("failed_perm", reason)
                    break

        await asyncio.sleep(0.4)

    return results
