"""Rebuild aggregation plans per trial so AQE cannot reuse a previous query stage."""
import time
from statistics import mean
from pyspark.sql import functions as F


def benchmark(joined, python_udf, native_expression, repetitions=3):
    factories = {
        'udf': lambda: joined.withColumn('distance_band', python_udf(F.col('distance_km'))).groupBy('distance_band').count(),
        'native': lambda: joined.withColumn('distance_band', native_expression).groupBy('distance_band').count(),
    }
    results = {}
    for name, factory in factories.items():
        results[name] = {r['distance_band']: r['count'] for r in factory().collect()}
    assert results['udf'] == results['native']
    durations = {'udf': [], 'native': []}
    for i in range(repetitions):
        # Alternate execution order to reduce one-sided warm-up bias.
        for name in (('udf', 'native') if i % 2 == 0 else ('native', 'udf')):
            frame = factories[name]()
            started = time.perf_counter()
            frame.collect()
            durations[name].append(time.perf_counter() - started)
    return {'counts': results['udf'], 'times_seconds': durations,
            'mean_seconds': {name: mean(values) for name, values in durations.items()},
            'conditions': 'same cached join, fresh query plan per trial, warm-up, alternating order'}
