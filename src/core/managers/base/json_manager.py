from __future__ import annotations

import asyncio
import json
import os
from abc import ABC
from contextlib import asynccontextmanager
from typing import Any, Callable, Dict, List, Union

import aiofiles

Key = Union[str, List[str]]


def _normalize_key(key: Key) -> List[str]:
    if isinstance(key, list):
        return key
    if key is None or key == "":
        return []
    return str(key).split(".")


def _set_in(d: Dict[str, Any], path: List[str], value: Any):
    cur = d
    for p in path[:-1]:
        if p not in cur or not isinstance(cur[p], dict):
            cur[p] = {}
        cur = cur[p]
    cur[path[-1]] = value


def _del_in(d: Dict[str, Any], path: List[str]):
    cur = d
    for p in path[:-1]:
        cur = cur.get(p)
        if not isinstance(cur, dict):
            raise KeyError(".".join(path))
    if path[-1] not in cur:
        raise KeyError(".".join(path))
    del cur[path[-1]]


class BaseJSONManager(ABC):
    def __init__(self, path: str, *, backup: bool = False):
        self.path = path
        self.backup = backup
        self._lock = asyncio.Lock()

    async def _ensure_file(self) -> None:
        dirpath = os.path.dirname(self.path)
        if dirpath and not os.path.exists(dirpath):
            os.makedirs(dirpath, exist_ok=True)
        if not os.path.exists(self.path):
            async with aiofiles.open(self.path, "w", encoding="utf-8") as f:
                await f.write("{}")

    async def _read(self) -> Dict[str, Any]:
        await self._ensure_file()
        async with aiofiles.open(self.path, "r", encoding="utf-8") as f:
            text = await f.read()
            if not text:
                return {}
            return json.loads(text)

    async def _write(self, data: Dict[str, Any]) -> None:
        tmp = self.path + ".tmp"
        if self.backup and os.path.exists(self.path):
            try:
                async with aiofiles.open(self.path, "r", encoding="utf-8") as oldf:
                    old = await oldf.read()
                async with aiofiles.open(
                    self.path + ".bak", "w", encoding="utf-8"
                ) as bakf:
                    await bakf.write(old)
            except Exception:
                pass

        async with aiofiles.open(tmp, "w", encoding="utf-8") as f:
            await f.write(json.dumps(data, ensure_ascii=False, indent=2))
        os.replace(tmp, self.path)

    async def get(self, key: Key, default: Any = None) -> Any | None:
        path = _normalize_key(key)
        async with self._lock:
            data = await self._read()
            if not path:
                return None
            cur = data
            for p in path:
                if not isinstance(cur, dict) or p not in cur:
                    return default
                cur = cur[p]
            return cur

    async def set(self, key: Key, value: Any) -> None:
        path = _normalize_key(key)
        if not path:
            raise ValueError("Key cannot be empty")
        async with self._lock:
            data = await self._read()
            _set_in(data, path, value)
            await self._write(data)

    async def delete(self, key: Key) -> bool:
        path = _normalize_key(key)
        if not path:
            raise ValueError("Key cannot be empty")
        async with self._lock:
            data = await self._read()
            try:
                _del_in(data, path)
            except KeyError:
                return False
            await self._write(data)
            return True

    async def exists(self, key: Key) -> bool:
        path = _normalize_key(key)
        async with self._lock:
            data = await self._read()
            if not path:
                return True
            cur = data
            for p in path:
                if not isinstance(cur, dict) or p not in cur:
                    return False
                cur = cur[p]
            return True

    async def all(self) -> Dict[str, Any]:
        async with self._lock:
            return await self._read()

    async def update(self, mapping: Dict[str, Any]) -> None:
        async with self._lock:
            data = await self._read()
            data.update(mapping)
            await self._write(data)

    async def find(self, predicate: Callable[[str, Any], bool]) -> List[Any]:
        async with self._lock:
            data = await self._read()
            res = []
            for k, v in data.items():
                try:
                    if predicate(k, v):
                        res.append(v)
                except Exception:
                    continue
            return res

    @asynccontextmanager
    async def transaction(self):
        await self._lock.acquire()
        try:
            data = await self._read()
            yield data
            await self._write(data)
        finally:
            self._lock.release()

    def sync_get(self, *args, **kwargs):
        return asyncio.get_event_loop().run_until_complete(self.get(*args, **kwargs))
