# Orion Cache Manual (sample document for API tests)

## Installation
Orion Cache is a fictional in-memory cache used to demonstrate document upload and retrieval.
Install it on Linux with the package manager and start the service.

## Eviction policy
The eviction policy of Orion Cache is LFU (least frequently used) with a decay factor of 0.8.
Entries that are accessed rarely are evicted first when memory is full.

## Networking
Orion Cache listens on port 7311 and supports TLS client certificates.
