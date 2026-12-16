# 1. Use Redis for slot locks

Date: 2026-03-02

## Status

Accepted

## Context

Two climbers can book the last slot at the same time. We need a lock that expires on its own.

## Decision

We use Redis SET NX with a 30 second TTL for each slot being booked.

## Consequences

One more service to run. Locks vanish if Redis restarts, which only means a rare double booking.
