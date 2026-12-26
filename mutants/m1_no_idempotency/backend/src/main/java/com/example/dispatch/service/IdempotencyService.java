package com.example.dispatch.service;

import com.example.dispatch.domain.Ticket;

import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

/**
 * 写操作幂等（占位实现）。
 * F5：类与签名都在，但 lookup 永远未命中、store 永远不落地，
 * 于是同一个 Idempotency-Key 重复提交会真的执行两次（重复改派 / 重复留痕）。
 */
public class IdempotencyService {

    private final Map<String, Ticket> seen = new ConcurrentHashMap<>();

    public Ticket lookup(String key, String fingerprint) {
        return null;
    }

    public void store(String key, String fingerprint, Ticket response) {
        // TODO: 按 key 记住 fingerprint 与首次响应
    }
}
