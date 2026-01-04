# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from redis import Redis


class RedisKVStore:

    __instance = None

    def __init__(
            self,
            **kwargs
    ):
        super().__init__()
        kv_details = kwargs
        redis = Redis(
            host=kv_details['host'],
            port=int(kv_details['port']),
            password=kv_details['password'],
            db=kv_details['db']
        )
        RedisKVStore.__instance = redis

    def get_connection(self):
        if RedisKVStore.__instance is None:
            RedisKVStore()
        return RedisKVStore.__instance
