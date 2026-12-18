<<<<<<< HEAD
# Deployment comparison

| | Local (docker compose on a team laptop or self-hosted runner) | Virtual machine (e.g. one cloud VM) | Managed containers (e.g. a cloud container service with managed database) |
|---|---|---|---|
| Cost | Free apart from hardware and electricity | Low and fixed monthly price for the VM | Highest: pay per container and managed database; check current provider pricing |
| Scaling | None; limited to one machine | Manual: bigger VM, or more VMs behind a load balancer | Automatic scale-out of containers; database scaling is managed |
| Availability | Depends on the laptop being on and online | One VM is a single point of failure unless you add a second | Built-in restarts, multiple zones, managed backups |
| Setup effort | Lowest: `docker compose up` | Medium: install Docker, secure the server, set up deploys | Medium to high: cloud account, networking, secrets, pipeline integration |
| Main risks | Laptop failure, no backups, not reachable by real users | Manual patching and security, downtime during deploys | Cost surprises, vendor lock-in, more moving parts to learn |
| Best for | Course project, demos, development | Small production systems with a small team | Production with real traffic and uptime requirements |

## Recommendation
For this project, local deployment is enough and is what the pipeline does. For real customers' money, managed containers with a managed database are the safer choice because of backups, failover and security patching.
=======
# Deployment options

This comparison is a planning document, not a cost quote. Prices depend on region, traffic, database sizing, and provider discounts; estimate them against the team's measured workload before deployment.

| Option | Cost | Scaling | Main risks and trade-offs |
|---|---|---|---|
| Local Docker Compose | Lowest fixed cost; uses a team-owned machine. | Manual; limited by that machine. | Good for coursework and demos, but no high availability; host failure or shutdown stops the system. |
| Cloud virtual machine with Compose | Predictable VM and storage cost; database backups and egress add cost. | Mostly vertical or manually replicated. | Team maintains OS, Docker, patching, backups, firewall, and recovery. |
| Managed container platform | Higher baseline and potentially variable resource/network costs. | Horizontal scaling and managed health checks are available. | Provider-specific configuration and IAM complexity; managed service and data-region choices affect cost and availability. |

## Recommendation

Use Compose for local development and the course demonstration. For a production-like deployment, compare one VM against a managed container service using a written workload estimate, recovery objectives, and operational ownership. Do not treat a local `docker compose up` as a highly available deployment.
>>>>>>> origin/main
