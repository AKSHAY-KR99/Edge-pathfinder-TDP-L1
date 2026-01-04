# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from app import app
from service_layer.uow.abstract_uow.elastic_uow import ElasticUoW
from infrastructure.adapters.elastic.pathfinder_elastic_adapter import PathfinderElasticAdapter


# DEFAULT_ELASTIC_OBJ = app.config['ELASTIC']
# DEFAULT_JOB_INDEX = app.config['ELASTIC_JOB_INDEX']
# DEFAULT_CANDIDATE_INDEX = app.config['ELASTIC_CANDIDATE_INDEX']
# DEFAULT_APPLICATION_INDEX = app.config['ELASTIC_APPLICATION_INDEX']


class PathfinderElasticUoW(ElasticUoW):

    def __init__(
            self,
            elastic_obj=app.config['ELASTIC'],
            job_index=app.config['ELASTIC_JOB_INDEX'],
            candidate_index=app.config['ELASTIC_CANDIDATE_INDEX'],
            application_index=app.config['ELASTIC_APPLICATION_INDEX']
    ):
        self.elastic_obj = elastic_obj
        self.job_index = job_index
        self.candidate_index = candidate_index
        self.application_index = application_index

    def __enter__(self):
        self.elastic = self.elastic_obj
        self.elastic_repo = PathfinderElasticAdapter(self.elastic_obj, self.job_index, self.candidate_index,
                                                           self.application_index)
        return super().__enter__()

    def __exit__(self, *args):
        super().__exit__(*args)
