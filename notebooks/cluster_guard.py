"""Fail quickly with resource evidence instead of queuing forever behind idle notebooks."""
import json
import urllib.request


def check_resources(cores=2, memory_mb=1024):
    with urllib.request.urlopen('http://spark-master:8080/json/', timeout=10) as response:
        master = json.load(response)
    workers = [w for w in master['workers'] if w['state'] == 'ALIVE']
    applications = [(a['id'], a['name'], a['state'], a['cores'])
                    for a in master['activeapps']]
    print('ALIVE workers:', len(workers), '| active applications:', applications)
    if not any(w['coresfree'] >= cores and w['memoryfree'] >= memory_mb for w in workers):
        raise RuntimeError(
            'No worker can fit this executor (2 cores, 1024 MiB). '
            'Save UI evidence and run spark.stop() in your previous project notebook. '
            'Do not stop another project without its owner approval. '
            f'Current applications: {applications}')
