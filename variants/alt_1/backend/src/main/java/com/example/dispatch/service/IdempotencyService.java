package com.example.dispatch.service;

import com.example.dispatch.domain.Ticket;
import com.example.dispatch.web.ApiException;

import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

/**
 * 写操作幂等（F5 修复点）。
 * 契约：
 *   - 未带 Idempotency-Key：不去重（每次照常执行）。
 *   - 同键 + 同指纹：重放首次成功响应，不产生第二条留痕记录。
 *   - 同键 + 不同指纹：409 IDEMPOTENCY_CONFLICT。
 */
public class IdempotencyService {

    private static final class Entry {
        final String fingerprint;
        final Ticket response;

        Entry(String fingerprint, Ticket response) {
            this.fingerprint = fingerprint;
            this.response = response;
        }
    }

    private final Map<String, Entry> seen = new ConcurrentHashMap<>();

    /** 命中重放则返回首次响应；未命中返回 null；同键不同指纹抛 409。 */
    public Ticket lookup(String key, String fingerprint) {
        if (key == null || key.isBlank()) {
            return null;
        }
        Entry entry = seen.get(key);
        if (entry == null) {
            return null;
        }
        if (!entry.fingerprint.equals(fingerprint)) {
            throw new ApiException(409, "IDEMPOTENCY_CONFLICT",
                    "幂等键 " + key + " 已被不同请求内容占用，请换一个 Idempotency-Key");
        }
        return entry.response;
    }

    public void store(String key, String fingerprint, Ticket response) {
        if (key == null || key.isBlank()) {
            return;
        }
        seen.put(key, new Entry(fingerprint, response));
    }
}
