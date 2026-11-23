"""Tenant-isolated user/role/resource graph; same Parquet inputs feed GraphX."""
import argparse
import time
from platform_common import *
from graphframes import GraphFrame


def generate_graph():
    vertices, edges = [], []
    for tenant in ('tenant_a', 'tenant_b', 'tenant_c'):
        for kind, count in [('user', 5), ('role', 3), ('resource', 4)]:
            for i in range(count):
                vertices.append((f'{tenant}:{kind}:{i}', tenant, kind, f'{kind}_{i}'))
        for u in range(5):
            roles = range(3) if u == 0 else [u % 3]
            edges.extend((f'{tenant}:user:{u}', f'{tenant}:role:{r}', tenant, 'HAS_ROLE') for r in roles)
        for r in range(3):
            for resource in range(4):
                if resource == 0 or resource % 3 == r:
                    edges.append((f'{tenant}:role:{r}', f'{tenant}:resource:{resource}', tenant, 'CAN_ACCESS'))
    # Sorted deterministic IDs make the GraphX Long mapping explicit and collision-free.
    vertices = [(v[0], i + 1, *v[1:]) for i, v in enumerate(sorted(vertices))]
    return vertices, edges


def run(run_id):
    spark = session('SaaS_Part6_GraphFrames', graph=True)
    base = ROOT + '/gold/graph_analysis/' + run_id
    try:
        rows, relationships = generate_graph()
        vertices = spark.createDataFrame(rows, 'id string, numeric_id long, tenant_id string, type string, label string').cache()
        edges = spark.createDataFrame(relationships, 'src string, dst string, tenant_id string, relationship string').cache()
        assert vertices.count() == vertices.select('id').distinct().count() == vertices.select('numeric_id').distinct().count()
        endpoints = (edges.alias('e').join(vertices.alias('s'), F.col('e.src') == F.col('s.id'), 'left')
            .join(vertices.alias('d'), F.col('e.dst') == F.col('d.id'), 'left'))
        invalid = endpoints.filter(F.col('s.id').isNull() | F.col('d.id').isNull()
            | (F.col('e.tenant_id') != F.col('s.tenant_id'))
            | (F.col('e.tenant_id') != F.col('d.tenant_id')))
        violations = invalid.count()
        assert violations == 0, 'Unauthorized cross-tenant edge or missing endpoint'
        save_json('part6_' + run_id + '_isolation.json', {'vertices': vertices.count(), 'edges': edges.count(), 'violations': violations})
        save_json('part6_' + run_id + '_vertices.json', [r.asDict() for r in vertices.collect()])
        save_json('part6_' + run_id + '_edges.json', [r.asDict() for r in edges.collect()])
        vertices.groupBy('tenant_id', 'type').count().show()
        edges.groupBy('tenant_id', 'relationship').count().show()
        for name, df in [('vertices', vertices), ('edges', edges)]:
            df.write.mode('errorifexists').partitionBy('tenant_id').parquet(base + '/input/' + name)
        graph = GraphFrame(vertices, edges)
        started = time.perf_counter()
        degrees = (vertices.join(graph.inDegrees, 'id', 'left').join(graph.outDegrees, 'id', 'left')
            .fillna(0, subset=['inDegree', 'outDegree'])
            .withColumn('degree', F.col('inDegree') + F.col('outDegree'))).cache()
        degrees.count()
        degree_seconds = time.perf_counter() - started
        started = time.perf_counter()
        motif = (graph.find('(u)-[ur]->(r); (r)-[rp]->(p)')
            .filter("ur.relationship = 'HAS_ROLE' AND rp.relationship = 'CAN_ACCESS'")
            .select(F.col('u.tenant_id').alias('tenant_id'), F.col('u.id').alias('user_id'),
                    F.col('r.id').alias('role_id'), F.col('p.id').alias('resource_id'))).cache()
        motif_count = motif.count()
        motif_seconds = time.perf_counter() - started
        roles = edges.filter("relationship = 'HAS_ROLE'").groupBy('src').count()
        many_roles = roles.filter('count >= 3').select(F.col('src').alias('id'), F.lit('roles >= 3').alias('reason'), F.col('count').alias('value'))
        exposed = edges.filter("relationship = 'CAN_ACCESS'").groupBy('dst').count().filter('count >= 3')
        exposed = exposed.select(F.col('dst').alias('id'), F.lit('incoming role grants >= 3').alias('reason'), F.col('count').alias('value'))
        anomalies = many_roles.unionByName(exposed).join(vertices.select('id', 'tenant_id'), 'id')
        for name, df in [('degrees', degrees), ('motifs', motif), ('anomalies', anomalies)]:
            df.show(20, truncate=False)
            df.write.mode('errorifexists').partitionBy('tenant_id').parquet(base + '/graphframes/' + name)
            save_json('part6_' + run_id + '_' + name + '.json', [r.asDict() for r in df.collect()])
        save_json('part6_' + run_id + '_timings.json', {'degrees_seconds': degree_seconds, 'motifs_seconds': motif_seconds, 'motifs': motif_count})
        # A source-derived subgraph diagram; this is not a screenshot.
        diagram = ['graph LR']
        for src, dst, tenant, relation in relationships:
            if tenant == 'tenant_a':
                diagram.append(f'  {src.replace(":", "_")}["{src}"] -->|{relation}| {dst.replace(":", "_")}["{dst}"]')
        (EVIDENCE / ('part6_' + run_id + '_subgraph.mmd')).write_text('\n'.join(diagram))
        snapshot(spark, 'part6_' + run_id + '_ui.json')
    finally:
        spark.stop()


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--run', default='demo')
    run(p.parse_args().run)
