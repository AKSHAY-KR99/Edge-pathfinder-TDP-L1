# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

import inspect
from infrastructure.adapters.sql import orm
from service_layer.uow.abstract_uow import queue_uow
from service_layer.uow.abstract_uow import elastic_uow
from service_layer.handlers import pathfinder_handlers
from service_layer.uow.sql_uow import pathfinder_sql_uow
from service_layer.uow.abstract_uow import pathfinder_uow
from service_layer.uow.queue_uow import pathfinder_queue_uow
from service_layer.uow.elastic_uow import pathfinder_elastic_uow
from service_layer.controllers.ds_controller import DSController
from service_layer.controllers.rules_controller import RulesController
from service_layer.message_buses.pathfinder_message_bus import PathfinderMessageBus


def bootstrap(
    start_orm: bool = True,
    uow: pathfinder_uow.PathfinderUoW = pathfinder_sql_uow.PathfinderSQLUoW(),
    elastic: elastic_uow.ElasticUoW = pathfinder_elastic_uow.PathfinderElasticUoW(),
    queue_conn: queue_uow.QueueUoW = pathfinder_queue_uow.PathfinderQueueUoW()
) -> PathfinderMessageBus:

    if start_orm:
        orm.start_pathfinder_mappers()

    ds_service = DSController()
    rules_service = RulesController()
    dependencies = {'uow': uow, 'elastic': elastic, 'queue_conn': queue_conn,
                    'ds_service': ds_service, 'rules_service': rules_service}
    injected_event_handlers = {
        event_type: [
            inject_dependencies(handler, dependencies)
            for handler in event_handlers
        ]
        for event_type, event_handlers in pathfinder_handlers.EVENT_HANDLERS.items()
    }
    injected_command_handlers = {
        command_type: inject_dependencies(handler, dependencies)
        for command_type, handler in pathfinder_handlers.COMMAND_HANDLERS.items()
    }

    return PathfinderMessageBus(
        uow=uow,
        elastic=elastic,
        queue_conn=queue_conn,
        ds_service=ds_service,
        rules_service=rules_service,
        event_handlers=injected_event_handlers,
        command_handlers=injected_command_handlers,
    )


def inject_dependencies(handler, dependencies):
    params = inspect.signature(handler).parameters
    deps = {
        name: dependency
        for name, dependency in dependencies.items()
        if name in params
    }
    return lambda message: handler(message, **deps)
