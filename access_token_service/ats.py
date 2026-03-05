import json
import logging
import os
from urllib.parse import urlparse
import json

from tornado.httpserver import HTTPServer
from tornado.httpclient import AsyncHTTPClient
from tornado.ioloop import IOLoop
from tornado.web import RequestHandler, Application, authenticated

from jupyterhub.services.auth import HubOAuthCallbackHandler, HubOAuthenticated
from jupyterhub.utils import url_path_join


class AccessTokenHandler(HubOAuthenticated, RequestHandler):
    ''' Respond to Access Token requests. '''
    async def _request_token(self, username: str) -> str:
        user_endpoint = f'{self.hub_auth.api_url}/users/{username}'
        headers = {
            'Authorization': f'token {self.hub_auth.api_token}',
        }
        client = AsyncHTTPClient()
        resp = await client.fetch(user_endpoint, headers=headers)
        return json.loads(resp.body)

    @authenticated
    async def get(self):
        user = self.get_current_user()
        logging.info(user)
        user_json = await self._request_token(user['name'])
        logging.info(user_json)
        self.set_header('content-type', 'application/json')
        self.write({'access_token': user_json['auth_state']['access_token']})


def main():
    app = Application(
        [
            (os.environ['JUPYTERHUB_SERVICE_PREFIX'], AccessTokenHandler),
            (
                url_path_join(
                    os.environ['JUPYTERHUB_SERVICE_PREFIX'], 'oauth_callback'
                ),
                HubOAuthCallbackHandler,
            ),
            (r'.*', AccessTokenHandler),
        ],
        cookie_secret=os.urandom(32),
    )

    http_server = HTTPServer(app)
    url = urlparse(os.environ['JUPYTERHUB_SERVICE_URL'])
    http_server.listen(url.port, url.hostname)
    logging.info(f'Access Token Service running on {url.hostname}:{url.port}')
    logging.info(f'Service Prefix: {os.environ["JUPYTERHUB_SERVICE_PREFIX"]}')
    IOLoop.current().start()
