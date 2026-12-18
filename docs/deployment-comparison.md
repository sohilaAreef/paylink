# Deployment options

This comparison is a planning document, not a cost quote. Prices depend on region, traffic, database sizing, and provider discounts; estimate them against the team's measured workload before deployment.

| Option | Cost | Scaling | Main risks and trade-offs |
|---|---|---|---|
| Local Docker Compose | Lowest fixed cost; uses a team-owned machine. | Manual; limited by that machine. | Good for coursework and demos, but no high availability; host failure or shutdown stops the system. |
| Cloud virtual machine with Compose | Predictable VM and storage cost; database backups and egress add cost. | Mostly vertical or manually replicated. | Team maintains OS, Docker, patching, backups, firewall, and recovery. |
| Managed container platform | Higher baseline and potentially variable resource/network costs. | Horizontal scaling and managed health checks are available. | Provider-specific configuration and IAM complexity; managed service and data-region choices affect cost and availability. |

## Recommendation

Use Compose for local development and the course demonstration. For a production-like deployment, compare one VM against a managed container service using a written workload estimate, recovery objectives, and operational ownership. Do not treat a local `docker compose up` as a highly available deployment.
