"""
The MIT License (MIT)

Copyright (c) 2022-present scrazzz

Permission is hereby granted, free of charge, to any person obtaining a
copy of this software and associated documentation files (the "Software"),
to deal in the Software without restriction, including without limitation
the rights to use, copy, modify, merge, publish, distribute, sublicense,
and/or sell copies of the Software, and to permit persons to whom the
Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in
all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS
OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING
FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER
DEALINGS IN THE SOFTWARE.
"""

from __future__ import annotations

import io
import os
import sys
import logging
from urllib.parse import quote
from typing import TYPE_CHECKING, Any, ClassVar, Coroutine, Dict, List, NamedTuple, Optional, TypeVar, Union

import requests
import aiohttp
import yarl

from . import __version__
from .errors import HTTPException
from .enums import Order, MediaType
from .utils import strip_ip

__all__ = ('ProxyAuth',)

_log = logging.getLogger(__name__)

if TYPE_CHECKING:
    from redgifs.types.gif import GetGifResponse, GifResponse
    from redgifs.types.image import ImageResponse, TrendingImagesResponse
    from redgifs.types.tags import TagsResponse, TagSuggestion
    from redgifs.types.user import CreatorResponse, CreatorsResponse, UserInfo

    T = TypeVar('T')
    Response = Coroutine[Any, Any, T]


class Route:
    BASE: ClassVar[str] = 'https://api.redgifs.com'

    def __init__(self, method: str, path: str, **parameters: Any) -> None:
        self.method: str = method
        self.path: str = path
        url: str = self.BASE + self.path
        if parameters:
            url = url.format_map({k: quote(v) if isinstance(v, str) else v for k, v in parameters.items()})
        self.url: str = url


class ProxyAuth(NamedTuple):
    """
    username: :class:`str`
        The username.
    password: :class:`str`
        The password.
    """

    username: str
    password: str


class HTTP:
    def __init__(
        self,
        session: Optional[requests.Session] = None,
        *,
        proxy: Optional[str] = None,
        proxy_auth: Optional[ProxyAuth] = None,
    ) -> None:
        if session is not None and session is not isinstance(session, requests.Session):
            raise RuntimeError('session is not of type requests.Session')

        self.__session: requests.Session = session or requests.Session()
        self.headers: Dict[str, str] = {
            'User-Agent': f'redgifs (https://github.com/scrazzz/redgifs {__version__}) Python/{sys.version[:3]}'
        }
        self.proxy: Optional[yarl.URL] = yarl.URL(proxy) if proxy else None
        self.proxy_auth: Optional[ProxyAuth] = proxy_auth

        # Set proxy
        if self.proxy:
            self._proxy = {self.proxy.scheme: str(self.proxy)}
        else:
            self._proxy = None

        # Set proxy auth
        if self.proxy_auth and self._proxy:
            self._proxy_auth = (self.proxy_auth.username, self.proxy_auth.password)
        else:
            self._proxy_auth = None

    def request(self, route: Route, **kwargs: Any) -> Any:
        url: str = route.url
        method: str = route.method
        r: requests.Response = self.__session.request(
            method, url, headers=self.headers, proxies=self._proxy, auth=self._proxy_auth, timeout=60.0, **kwargs
        )
        _log.debug(f'{method} {url} returned code: {r.status_code}')
        js = r.json()
        if r.status_code == 200:
            _log.debug(f'{method} {url} received: {js}')
            return js
        else:
            raise HTTPException(r, js)

    def close(self) -> None:
        pass

    # TODO: Implement OAuth login support
    def login(self, username: Optional[str] = None, password: Optional[str] = None) -> None:
        if (username and password) is None:
            temp_token = self.get_temp_token()['token']
            self.headers['authorization'] = f'Bearer {temp_token}'
        else:
            raise NotImplementedError

    def get_temp_token(self):
        return self.request(Route('GET', '/v2/auth/temporary'))

    # GIF methods

    def get_tags(self, **params: Any) -> TagsResponse:
        pass

    def get_gif(self, id: str, **params: Any) -> GetGifResponse:
        pass

    def search(self, search_text: str, order: Order, count: int, page: int, **params: Any) -> GifResponse:
        pass

    def get_top_this_week(self, count: int, page: int, type: MediaType, **params) -> GifResponse:
        pass

    # User/Creator methods

    def search_creators(
        self, page: int, order: Order, verified: bool, tags: Optional[List[str]], **params: Any
    ) -> CreatorsResponse:
        pass

    def search_creator(
        self, username: str, page: int, count: int, order: Order, type: MediaType, **params
    ) -> CreatorResponse:
        pass

    def get_user(self, username: str, **params) -> UserInfo:
        pass

    def get_trending_gifs(self) -> GifResponse:
        pass

    # Pic methods

    def search_image(self, search_text: str, order: Order, count: int, page: int, **params: Any) -> ImageResponse:
        pass

    def get_trending_images(self) -> TrendingImagesResponse:
        pass

    # Tag methods

    def get_trending_tags(self) -> TagsResponse:
        pass

    def get_tag_suggestions(self, query: str) -> List[TagSuggestion]:
        pass

    # download

    def download(
        self, url: str, fp: Union[str, bytes, os.PathLike[Any], io.BufferedIOBase]
    ) -> Union[Coroutine[Any, Any, int], int]:
        """A friendly method to download a RedGifs media."""
        pass


class AsyncHttp:
    def __init__(
        self,
        session: Optional[aiohttp.ClientSession] = None,
        *,
        proxy: Optional[str] = None,
        proxy_auth: Optional[ProxyAuth] = None,
    ) -> None:
        if session is not None and session is not isinstance(session, aiohttp.ClientSession):
            raise RuntimeError('session is not of type aiohttp.ClientSession')

        self.__session: aiohttp.ClientSession = session or aiohttp.ClientSession()
        self.headers: Dict[str, str] = {
            'User-Agent': f'redgifs (https://github.com/scrazzz/redgifs {__version__}) Python/{sys.version[:3]}'
        }
        self.proxy: Optional[yarl.URL] = yarl.URL(proxy) if proxy else None
        self.proxy_auth: Optional[ProxyAuth] = proxy_auth

        # Set proxy auth
        if self.proxy_auth and self.proxy:
            self._proxy_auth = aiohttp.BasicAuth(self.proxy_auth.username, self.proxy_auth.password)
        else:
            self._proxy_auth = None

    async def request(self, route: Route, **kwargs: Any) -> Any:
        url: str = route.url
        method: str = route.method
        async with self.__session.request(
            method,
            url,
            headers=self.headers,
            proxy=str(self.proxy) if self.proxy else None,
            proxy_auth=self._proxy_auth,
            **kwargs,
        ) as resp:
            _log.debug(f'{method} {url} returned code: {resp.status}')
            js = await resp.json()
            if resp.status == 200:
                _log.debug(f'{method} {url} received: {js}')
                return js
            else:
                raise HTTPException(resp, js)

    async def close(self) -> None:
        pass

    async def get_temp_token(self):
        return await self.request(Route('GET', '/v2/auth/temporary'))

    # TODO: Implement OAuth login support
    async def login(self, username: Optional[str] = None, password: Optional[str] = None) -> None:
        if (username and password) is None:
            temp_token = await self.get_temp_token()
            self.headers['authorization'] = f'Bearer {temp_token["token"]}'
        else:
            raise NotImplementedError

    # GIF methods

    def get_tags(self, **params: Any) -> Response[TagsResponse]:
        pass

    def get_gif(self, id: str, **params: Any) -> Response[GetGifResponse]:
        pass

    def search(self, search_text: str, order: Order, count: int, page: int, **params: Any) -> Response[GifResponse]:
        pass

    def get_top_this_week(self, count: int, page: int, type: MediaType, **params) -> Response[GifResponse]:
        pass

    # User/Creator methods

    def search_creators(
        self, page: int, order: Order, verified: bool, tags: Optional[List[str]], **params: Any
    ) -> Response[CreatorsResponse]:
        pass

    def search_creator(
        self, username: str, page: int, count: int, order: Order, type: MediaType, **params
    ) -> Response[CreatorResponse]:
        pass

    def get_user(self, username: str, **params) -> Response[UserInfo]:
        pass

    def get_trending_gifs(self) -> Response[GifResponse]:
        pass

    # Pic methods

    def search_image(self, search_text: str, order: Order, count: int, page: int, **params: Any) -> Response[ImageResponse]:
        pass

    def get_trending_images(self) -> Response[TrendingImagesResponse]:
        pass

    # Tag methods

    def get_trending_tags(self) -> Response[TagsResponse]:
        pass

    def get_tag_suggestions(self, query: str) -> Response[List[TagSuggestion]]:
        pass

    # download

    async def download(self, url: str, fp: Union[str, bytes, os.PathLike[Any], io.BufferedIOBase]) -> int:
        pass
