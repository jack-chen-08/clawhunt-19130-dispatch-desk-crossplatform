package com.example.dispatch.service;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;

/** 请求指纹：同幂等键 + 同指纹 = 重放，同键不同指纹 = 冲突。 */
public final class Fingerprints {

    private Fingerprints() {
    }

    public static String of(String kind, String id, String value) {
        try {
            MessageDigest md = MessageDigest.getInstance("SHA-256");
            byte[] d = md.digest((kind + "|" + id + "|" + value).getBytes(StandardCharsets.UTF_8));
            StringBuilder sb = new StringBuilder(32);
            for (int i = 0; i < 16; i++) {
                sb.append(String.format("%02x", d[i]));
            }
            return sb.toString();
        } catch (Exception e) {
            throw new IllegalStateException(e);
        }
    }
}
