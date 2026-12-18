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
