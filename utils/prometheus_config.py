# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

import time
from flask import request, Flask
from prometheus_flask_exporter import PrometheusMetrics


def integrate_prometheus_metrics(app: Flask):
    metrics = PrometheusMetrics(app)
    metrics.info('tdp_l1', 'TDP L1', version='1.0.0')

    metrics.register_default(
        metrics.summary(
            'by_path_method_time_stamp_summary', 'Request summary by request paths, method, timestamp',
            labels={
                'path': lambda: request.path,
                'method': lambda: request.method,
                'status': lambda r: r.status_code,
                'response_time': lambda: time.time()
            }
        )
    )
    return metrics