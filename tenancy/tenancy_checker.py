# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form
#from flask_api import status

from app import app
from flask import request
from functools import wraps
from sqlalchemy.orm import sessionmaker
from infrastructure.kv_store.redis import RedisKVStore
from infrastructure.db.db_interface import DBInterface
from infrastructure.queue.queue_interface import QueueInterface
from service_layer.controllers.ds_controller import DSController
from service_layer.controllers.rules_controller import RulesController
from service_layer.service_interfaces.ds_interface import DSInterface
from service_layer.controllers.minio_controller import MinIOController
from service_layer.uow.sql_uow.masters_sql_uow import MastersSQLUoW
from service_layer.uow.sql_uow.pathfinder_sql_uow import PathfinderSQLUoW
from service_layer.uow.queue_uow.pathfinder_queue_uow import PathfinderQueueUoW
from service_layer.uow.elastic_uow.pathfinder_elastic_uow import PathfinderElasticUoW


def fetch_tenant(
        uow: PathfinderSQLUoW, elastic: PathfinderElasticUoW, queue_conn: PathfinderQueueUoW, ds_service: DSController,
        rules_service: RulesController
):
    def tenant_spec(func):
        @wraps(func)
        def tenancy_wrapper(*args, **kwargs):
            tenant_id = request.headers.get('TENANT-ID')
            if tenant_id is not None and app.config['APP_MODE'] != 'dev':
                tenants = app.config['TENANTS']
                if tenants is not False and app.config['APP_MODE'] != 'dev':
                    if tenants.get(tenant_id, False) is not False:
                        tenant_details = tenants[tenant_id]
                        tenant_db_interface = DBInterface(tenant_details['db'])
                        uow.session_factory = sessionmaker(bind=tenant_db_interface.db_interface, twophase=False, autocommit=False, autoflush=False)
                        elastic.elastic_obj = DBInterface(tenant_details.get('elastic')).db_interface
                        elastic.job_index = tenant_details.get('elastic').get('job_index')
                        elastic.candidate_index = tenant_details.get('elastic').get('candidate_index')
                        queue_conn.queue_obj = QueueInterface(tenant_details.get('queue')).queue_interface
                        queue_conn.tasks = tenant_details.get('tasks')
                        queue_conn.tenant = tenant_id
                        kv_store = RedisKVStore(
                            host=tenant_details.get('kv_store').get('host'),
                            port=tenant_details.get('kv_store').get('port'),
                            password=tenant_details.get('kv_store').get('password'),
                            db=tenant_details.get('kv_store').get('db')
                        ).get_connection()
                        minio = MinIOController(**tenant_details.get('minio'))
                        ds_service.headers['TENANT-ID'] = tenant_id
                        rules_service.headers['TENANT-ID'] = tenant_id
                        tenant_specifications = dict()
                        tenant_specifications['uow'] = uow
                        tenant_specifications['elastic'] = elastic
                        tenant_specifications['queue_conn'] = queue_conn
                        tenant_specifications['kv_store'] = kv_store
                        tenant_specifications['kv_expiry'] = tenant_details.get('kv_store').get('expiry')
                        tenant_specifications['minio'] = minio
                        tenant_specifications['tenant_id'] = tenant_id
                        tenant_specifications['ds_service'] = ds_service
                        tenant_specifications['rules_service'] = rules_service
                        tenant_specifications.update(kwargs)
                        return func(*args, **tenant_specifications)
                    else:
                        return {'response': False, 'message': 'Specified Tenant Id has not been configured'}, 403
                    
                elif app.config['APP_MODE'] == 'dev':
                    tenant_specifications = dict()
                    tenant_specifications['uow'] = uow
                    tenant_specifications['elastic'] = elastic
                    tenant_specifications['queue_conn'] = queue_conn
                    tenant_specifications['kv_store'] = app.config['KV_STORE']
                    tenant_specifications['kv_expiry'] = app.config['KV_KEY_EXPIRY']
                    tenant_specifications['minio'] = app.config['MINIO']
                    tenant_specifications['tenant_id'] = tenant_id
                    tenant_specifications['ds_service'] = ds_service
                    tenant_specifications['rules_service'] = rules_service
                    tenant_specifications.update(kwargs)
                    return func(*args, **tenant_specifications)
                else:
                    return {'response': False, 'message': 'No Tenants Configured'}, 403
                
            elif app.config['APP_MODE'] == 'dev':
                tenant_specifications = dict()
                tenant_specifications['uow'] = uow
                tenant_specifications['elastic'] = elastic
                tenant_specifications['queue_conn'] = queue_conn
                tenant_specifications['kv_store'] = app.config['KV_STORE']
                tenant_specifications['kv_expiry'] = app.config['KV_KEY_EXPIRY']
                tenant_specifications['minio'] = app.config['MINIO']
                tenant_specifications['tenant_id'] = tenant_id
                tenant_specifications['ds_service'] = ds_service
                tenant_specifications['rules_service'] = rules_service
                tenant_specifications.update(kwargs)
                return func(*args, **tenant_specifications)
            else:
                return {'response': False, 'message': 'TENANT-ID not found in request header'}, 403

        return tenancy_wrapper

    return tenant_spec


def fetch_tenant_auth(tenant_id):
    tenants = app.config['TENANTS']
    if tenants is not False:
        tenant_details = tenants[tenant_id]
        kv_store = RedisKVStore(
            host=tenant_details.get('kv_store').get('host'),
            port=tenant_details.get('kv_store').get('port'),
            password=tenant_details.get('kv_store').get('password'),
            db=tenant_details.get('kv_store').get('db')
        ).get_connection()
        return {'response': True, 'kv_store': kv_store, 'kv_expiry': tenant_details.get('kv_store').get('expiry')}
    elif tenants is False and app.config['APP_MODE'] == 'dev':
        return {'response': True, 'kv_store': app.config['KV_STORE'], 'kv_expiry': app.config['KV_KEY_EXPIRY']}
    else:
        return {'response': False, 'message': 'Specified Tenant Id has not been configured'}


def fetch_masters_tenant(uow: MastersSQLUoW):
    def tenant_spec(func):
        @wraps(func)
        def tenancy_wrapper(*args, **kwargs):
            tenant_id = request.headers.get('TENANT-ID')
            if tenant_id is not None and app.config['APP_MODE'] != 'dev':
                tenants = app.config['TENANTS']
                if tenants is not False and app.config['APP_MODE'] != 'dev':
                    if tenants.get(tenant_id, False) is not False:
                        tenant_details = tenants[tenant_id]
                        tenant_db_interface = DBInterface(tenant_details['db'])
                        uow.session_factory = sessionmaker(bind=tenant_db_interface.db_interface, twophase=False)
                        kv_store = RedisKVStore(
                            host=tenant_details.get('kv_store').get('host'),
                            port=tenant_details.get('kv_store').get('port'),
                            password=tenant_details.get('kv_store').get('password'),
                            db=tenant_details.get('kv_store').get('db')
                        ).get_connection()
                        minio = MinIOController(**tenant_details.get('minio'))
                        tenant_specifications = dict()
                        tenant_specifications['uow'] = uow
                        tenant_specifications['kv_store'] = kv_store
                        tenant_specifications['kv_expiry'] = tenant_details.get('kv_store').get('expiry')
                        tenant_specifications['minio'] = minio
                        tenant_specifications.update(kwargs)
                        return func(*args, **tenant_specifications)
                    else:
                        return {'response': False, 'message': 'Specified Tenant Id has not been configured'}, 403
                elif app.config['APP_MODE'] == 'dev':
                    tenant_specifications = dict()
                    tenant_specifications['uow'] = uow
                    tenant_specifications['minio'] = app.config['MINIO']
                    tenant_specifications['kv_store'] = app.config['KV_STORE']
                    tenant_specifications['kv_expiry'] = app.config['KV_KEY_EXPIRY']
                    tenant_specifications.update(kwargs)
                    return func(*args, **tenant_specifications)
                else:
                    return {'response': False, 'message': 'No Tenants Configured'}, 403
            elif app.config['APP_MODE'] == 'dev':
                tenant_specifications = dict()
                tenant_specifications['uow'] = uow
                tenant_specifications['kv_store'] = app.config['KV_STORE']
                tenant_specifications['minio'] = app.config['MINIO']
                tenant_specifications['kv_expiry'] = app.config['KV_KEY_EXPIRY']
                tenant_specifications.update(kwargs)
                return func(*args, **tenant_specifications)
            else:
                return {'response': False, 'message': 'TENANT-ID not found in request header'}, 403

        return tenancy_wrapper

    return tenant_spec


def fetch_ds_tenant(ds_service: DSInterface):
    def tenant_spec(func):
        @wraps(func)
        def tenancy_wrapper(*args, **kwargs):
            tenant_id = request.headers.get('TENANT-ID')
            if tenant_id is not None and app.config['APP_MODE'] != 'dev':
                tenants = app.config['TENANTS']
                if tenants is not False and app.config['APP_MODE'] != 'dev':
                    if tenants.get(tenant_id, False) is not False:
                        tenant_details = tenants[tenant_id]
                        kv_store = RedisKVStore(
                            host=tenant_details.get('kv_store').get('host'),
                            port=tenant_details.get('kv_store').get('port'),
                            password=tenant_details.get('kv_store').get('password'),
                            db=tenant_details.get('kv_store').get('db')
                        ).get_connection()
                        ds_obj = DSInterface(tenant_details.get('ds_interface_config')).ds_interface
                        ds_obj.ds.headers['TENANT-ID'] = tenant_id
                        tenant_specifications = dict()
                        tenant_specifications['kv_store'] = kv_store
                        tenant_specifications['kv_expiry'] = tenant_details.get('kv_store').get('expiry')
                        tenant_specifications['ds_service'] = ds_obj
                        tenant_specifications.update(kwargs)
                        return func(*args, **tenant_specifications)
                    else:
                        return {'response': False, 'message': 'Specified Tenant Id has not been configured'}, 403
                elif app.config['APP_MODE'] == 'dev':
                    tenant_specifications = dict()
                    tenant_specifications['kv_store'] = app.config['KV_STORE']
                    tenant_specifications['kv_expiry'] = app.config['KV_KEY_EXPIRY']
                    tenant_specifications['ds_service'] = ds_service.ds_interface
                    tenant_specifications.update(kwargs)
                    return func(*args, **tenant_specifications)
                else:
                    return {'response': False, 'message': 'No Tenants Configured'}, 403
            elif app.config['APP_MODE'] == 'dev':
                tenant_specifications = dict()
                tenant_specifications['kv_store'] = app.config['KV_STORE']
                tenant_specifications['kv_expiry'] = app.config['KV_KEY_EXPIRY']
                tenant_specifications['ds_service'] = ds_service.ds_interface
                tenant_specifications.update(kwargs)
                return func(*args, **tenant_specifications)
            else:
                return {'response': False, 'message': 'TENANT-ID not found in request header'}, 403

        return tenancy_wrapper

    return tenant_spec
