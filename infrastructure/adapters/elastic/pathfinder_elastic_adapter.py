# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form
from elasticsearch7 import Elasticsearch

from domain.abstract_repositories.elastic_repository import ElasticRepository


class PathfinderElasticAdapter(ElasticRepository):

    def __init__(self, elastic_obj, job_index, candidate_index, application_index):
        super().__init__()
        self.elastic: Elasticsearch = elastic_obj
        self.job_index = job_index
        self.candidate_index = candidate_index
        self.application_index = application_index

    def _upsert_job(self, body: dict, doc_id: str):
        return self.elastic.index(index=self.job_index, body=body, id=doc_id, refresh=True)

    def _job_search(self, query: dict, source: list):
        return self.elastic.search(index=self.job_index, body=query, _source=source)

    def _upsert_candidate(self, body: dict, doc_id: str):
        return self.elastic.index(index=self.candidate_index, body=body, id=doc_id, refresh=True)

    def _get_candidate_by_id(self, doc_id: str):
        return self.elastic.get(index=self.candidate_index, id=doc_id)

    def _get_candidate_by_id_tenants(self, doc_id: str):
        return self.elastic.get(index="pathfinder_virtusa_candidate_index", id=doc_id)

    def _upsert_applications(self, body: dict, doc_id: str):
        return self.elastic.index(index=self.application_index, body=body, id=doc_id, refresh=True)

    def _job_count(self, query: dict ):
        return self.elastic.count(index=self.job_index, body=query)

    def _delete_candidate_visa(self, query: dict, doc_id: str):
        return self.elastic.update(index=self.candidate_index, body=query, doc_type='_doc', id=doc_id, refresh=True)

    def _update_candidate_visa(self, query: dict, doc_id: str):
        return self.elastic.update(index=self.candidate_index, body=query, doc_type='_doc', id=doc_id, refresh=True)

    def _delete_candidate_cert(self, query: dict, doc_id: str):
        return self.elastic.update(index=self.candidate_index, body=query, doc_type='_doc', id=doc_id, refresh=True)

    def _update_candidate_cert(self, query: dict, doc_id: str):
        return self.elastic.update(index=self.candidate_index, body=query, doc_type='_doc', id=doc_id, refresh=True)

    def _delete_candidate_education(self, query: dict, doc_id: str):
        return self.elastic.update(index=self.candidate_index, body=query, doc_type='_doc', id=doc_id, refresh=True)

    def _update_candidate_education(self, query: dict, doc_id: str):
        return self.elastic.update(index=self.candidate_index, body=query, doc_type='_doc', id=doc_id, refresh=True)

    def _delete_candidate_project(self, query: dict, doc_id: str):
        return self.elastic.update(index=self.candidate_index, body=query, doc_type='_doc', id=doc_id, refresh=True)

    def _update_candidate_project(self, query: dict, doc_id: str):
        return self.elastic.update(index=self.candidate_index, body=query, doc_type='_doc', id=doc_id, refresh=True)

    def _delete_candidate_skill(self, query: dict, doc_id: str):
        return self.elastic.update(index=self.candidate_index, body=query, doc_type='_doc', id=doc_id, refresh=True)

    def _update_candidate_skill(self, query: dict, doc_id: str):
        return self.elastic.update(index=self.candidate_index, body=query, doc_type='_doc', id=doc_id, refresh=True)

    def _delete_candidate_work_exp(self, query: dict, doc_id: str):
        return self.elastic.update(index=self.candidate_index, body=query, doc_type='_doc', id=doc_id, refresh=True)

    def _update_candidate_work_exp(self, query: dict, doc_id: str):
        return self.elastic.update(index=self.candidate_index, body=query, doc_type='_doc', id=doc_id, refresh=True)
