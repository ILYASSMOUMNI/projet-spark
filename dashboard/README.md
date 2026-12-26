# PulseLake SaaS — Dashboard Next.js (EMSI 5IASD 3)

Tableau de bord analytique multi-tenant connecté aux résultats vérifiés du pipeline Big Data (`report/evidence/`, campagne `verified_20261123_141754`).

## Lancement local

```bash
cd dashboard
npm install
npm run dev
```

Ouvrir ensuite `http://localhost:3000` (API JSON disponible sur `http://localhost:3000/api/analytics`).

## Vues disponibles

1. **Vue d'ensemble** : KPIs globaux (CA batch, Silver unique, Delta Gold, isolation multi-tenant), fenêtres Tumbling 10 min interactives, classement des 5 villes et aperçu du graphe multi-tenant.
2. **Batch & performances** : benchmarks contrôlés RDD vs DataFrame (`×2,40`) et UDF vs Natif (`×2,36`), Top 5 restaurants (`takeOrdered`), répartition `distance_band` et table ville × catégorie.
3. **Streaming & Delta Lake** : reprise après coupure de 2 minutes (offsets Kafka avant/après par partition), historique `DESCRIBE HISTORY` (v0 à v3), preuve du watermark 10 min (événements +900 s), taux d'annulation Sliding et sessions livreurs.
4. **Graphe multi-tenant** : sélecteur de tenant isolé (`tenant_a`, `tenant_b`, `tenant_c`), graphe SVG interactif `Utilisateurs → Rôles → Ressources`, inspection PageRank GraphX, alertes structurelles et concordance GraphFrames / GraphX.
