# System design interview notes

## A structured approach (use this order)
1. Clarify requirements. Functional requirements say what the system does (users shorten a URL and are redirected). Non-functional requirements cover scale, latency, availability, consistency and durability. Ask about the number of users, read/write ratio and data size.
2. Estimate scale with back-of-the-envelope numbers: requests per second (daily requests / 86,400), storage per year, and bandwidth. These numbers justify later choices.
3. Define the API: the main endpoints with inputs and outputs (POST /urls returns a short code; GET /{code} redirects).
4. Design the data model: entities, key fields, and the choice of SQL or NoSQL with a reason.
5. Draw the high-level design: clients, load balancer, stateless application servers, cache, database, and any queues or object storage.
6. Deep-dive into the hardest parts: bottlenecks, scaling, failure handling.
7. Discuss trade-offs and what you would do with more time.
Interviewers reward clear reasoning and trade-offs more than naming many technologies.

## Scaling
Vertical scaling adds more CPU or memory to one machine; it is simple but has a ceiling and a single point of failure. Horizontal scaling adds more machines behind a load balancer; it needs stateless servers, so session data moves to a shared store such as Redis.

## Load balancing
A load balancer spreads requests across servers and removes unhealthy ones using health checks. Algorithms include round robin, least connections and consistent hashing. Layer 4 balancers route by IP and port; layer 7 balancers route by HTTP content such as path. Use more than one load balancer to avoid a single point of failure.

## Caching
A cache stores frequently read data in memory (Redis, Memcached) to cut latency and database load. Cache-aside (lazy loading): the application reads from the cache, and on a miss reads the database and fills the cache. Write-through writes to the cache and database together; write-back writes to the cache first and the database later, which is faster but risks data loss. Eviction policies include LRU (least recently used) and LFU (least frequently used). Set a time-to-live (TTL) to limit stale data. A CDN caches static files close to users.

## Databases at scale
Replication copies data to several nodes: a primary handles writes and replicas serve reads, which improves read throughput and availability but replicas can lag (eventual consistency). Sharding (partitioning) splits data across databases by a shard key, such as user_id; a good key spreads load evenly and avoids hot spots. Consistent hashing reduces data movement when shards are added. Choose SQL for transactions and relationships, and NoSQL for very high write volume, flexible schemas or simple key-based access.

## Consistency and the CAP theorem
In a distributed system with a network partition, you must choose consistency (every read sees the latest write) or availability (every request gets a response). Banking systems favour consistency; social feeds usually favour availability with eventual consistency.

## Asynchronous processing
A message queue (Kafka, RabbitMQ, SQS) decouples producers from consumers, absorbs traffic spikes and lets slow work (sending emails, processing video) run in the background. Consumers should be idempotent because messages can be delivered more than once.

## Reliability
Remove single points of failure with redundancy. Use retries with exponential backoff, timeouts, circuit breakers, rate limiting (token bucket) and health checks. Monitor with metrics, logs and alerts. Back up data and test restores.

## Classic designs in brief
- URL shortener: generate a unique short code (base62 encoding of an auto-increment ID or a hash with collision checks), store code → long URL in a key-value store, cache popular codes, use 301 or 302 redirects. Reads far exceed writes.
- Rate limiter: token bucket or sliding window counters per user or IP stored in Redis; return HTTP 429 when the limit is exceeded.
- Chat application: WebSockets for real-time delivery, a message store partitioned by conversation, delivery and read receipts, presence service, and push notifications for offline users.
- News feed: fan-out on write (push posts to followers' feeds; fast reads, costly for celebrities) versus fan-out on read (build the feed when requested); hybrid approaches treat celebrities differently.
- File storage (like Google Drive): split files into chunks, store them in object storage (S3), keep metadata in a database, deduplicate chunks by hash, and sync changes.

## Communicating a design
State assumptions aloud, draw boxes and arrows, explain why each component exists, and name at least one trade-off for every major choice. If the interviewer pushes on a bottleneck, propose a concrete fix (add a cache, shard by user_id, add a queue).
