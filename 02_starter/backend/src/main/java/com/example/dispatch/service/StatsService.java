package com.example.dispatch.service;

import com.example.dispatch.domain.Ticket;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * 统计口径（F7 修复点之一）：completionRate = done / total，四舍五入 3 位小数。
 * 分母是全部工单，不是「已派单及以后」的子集。
 */
public class StatsService {

    public Map<String, Object> compute(List<Ticket> all) {
        Map<String, Integer> byStatus = new LinkedHashMap<>();
        byStatus.put("open", 0);
        byStatus.put("assigned", 0);
        byStatus.put("working", 0);
        byStatus.put("done", 0);
        Map<String, Integer> byPriority = new LinkedHashMap<>();
        byPriority.put("high", 0);
        byPriority.put("medium", 0);
        byPriority.put("low", 0);

        int unassigned = 0;
        for (Ticket t : all) {
            byStatus.merge(t.status, 1, Integer::sum);
            byPriority.merge(t.priority, 1, Integer::sum);
            if (t.assignee == null || t.assignee.isBlank()) {
                unassigned++;
            }
        }
        int total = all.size();
        int done = byStatus.getOrDefault("done", 0);
        // F7（统计口径）：分母错用了「已派单及以后」的工单数，
        // 待派单的工单被漏算，完成率虚高。
        int handled = done + byStatus.getOrDefault("working", 0) + byStatus.getOrDefault("assigned", 0);
        double rate = handled == 0 ? 0.0 : Math.round((done * 1000.0) / handled) / 1000.0;

        Map<String, Object> out = new LinkedHashMap<>();
        out.put("total", total);
        out.put("byStatus", byStatus);
        out.put("byPriority", byPriority);
        out.put("unassigned", unassigned);
        out.put("completionRate", rate);
        return out;
    }
}
