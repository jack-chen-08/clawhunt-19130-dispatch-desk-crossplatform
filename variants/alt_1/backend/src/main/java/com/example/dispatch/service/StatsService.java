package com.example.dispatch.service;

import com.example.dispatch.domain.Ticket;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

/**
 * alt_1 独立写法：用 Stream 分组计数 + BigDecimal 三位小数四舍五入。
 * 行为与 03_reference 完全一致（字段名、口径、精度都相同），只是实现路径不同。
 */
public class StatsService {

    private static final List<String> STATUS_KEYS = List.of("open", "assigned", "working", "done");
    private static final List<String> PRIORITY_KEYS = List.of("high", "medium", "low");

    public Map<String, Object> compute(List<Ticket> all) {
        Map<String, Long> statusCount = all.stream()
                .collect(Collectors.groupingBy(t -> t.status, Collectors.counting()));
        Map<String, Long> prioCount = all.stream()
                .collect(Collectors.groupingBy(t -> t.priority, Collectors.counting()));

        Map<String, Object> byStatus = new LinkedHashMap<>();
        for (String k : STATUS_KEYS) {
            byStatus.put(k, statusCount.getOrDefault(k, 0L).intValue());
        }
        Map<String, Object> byPriority = new LinkedHashMap<>();
        for (String k : PRIORITY_KEYS) {
            byPriority.put(k, prioCount.getOrDefault(k, 0L).intValue());
        }

        int total = all.size();
        int done = statusCount.getOrDefault("done", 0L).intValue();
        int unassigned = (int) all.stream().filter(t -> t.assignee == null).count();
        double rate = total == 0
                ? 0.0
                : BigDecimal.valueOf(done)
                        .divide(BigDecimal.valueOf(total), 3, RoundingMode.HALF_UP)
                        .doubleValue();

        Map<String, Object> out = new LinkedHashMap<>();
        out.put("total", total);
        out.put("byStatus", byStatus);
        out.put("byPriority", byPriority);
        out.put("unassigned", unassigned);
        out.put("completionRate", rate);
        return out;
    }
}
