# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from typing import Callable, Dict, List, Union, Type

import rollbar

from service_layer.uow.abstract_uow.queue_uow import QueueUoW
from service_layer.uow.abstract_uow.elastic_uow import ElasticUoW
from service_layer.uow.abstract_uow.pathfinder_uow import PathfinderUoW
from domain.commands.pathfinder_commands import PathfinderCommand
from domain.events.pathfinder_events import PathfinderEvent
from service_layer.service_interfaces.ds_interface import DSInterface
from service_layer.service_interfaces.rules_interface import RulesInterface

Message = Union[PathfinderCommand, PathfinderEvent]


class PathfinderMessageBus:

    def __init__(
            self,
            uow: PathfinderUoW,
            elastic: ElasticUoW,
            queue_conn: QueueUoW,
            ds_service: DSInterface,
            rules_service: RulesInterface,
            event_handlers: Dict[Type[PathfinderEvent], List[Callable]],
            command_handlers: Dict[Type[PathfinderCommand], Callable]
    ):
        self.uow = uow
        self.elastic = elastic
        self.queue_conn = queue_conn
        self.ds_service = ds_service
        self.rules_service = rules_service
        self.event_handlers = event_handlers
        self.command_handlers = command_handlers

    def handle(self, message: Message):
        self.queue = [message]
        while self.queue:
            message = self.queue.pop(0)
            if isinstance(message, PathfinderEvent):
                self.handle_event(message)
            elif isinstance(message, PathfinderCommand):
                self.handle_command(message)
            else:
                raise Exception(f'{message} was not an Event or Command')

    def handle_event(self, event: PathfinderEvent):
        for handler in self.event_handlers[type(event)]:
            try:
                handler(event)
                self.queue.extend(self.uow.collect_new_events())
            except Exception as ex:
                rollbar.report_exc_info()
                raise

    def handle_command(self, command: PathfinderCommand):
        try:
            handler = self.command_handlers[type(command)]
            handler(command)
            self.queue.extend(self.uow.collect_new_events())  # Don't mess with this line.
        except Exception as ex:
            raise