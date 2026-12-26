package com.example.dispatch.service;

import com.example.dispatch.domain.Ticket;
import com.example.dispatch.web.ApiException;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.stream.Collectors;

/**
 * 查询侧口径（F7 修复点之一：排序）。
 * 默认排序 = priority_desc：high → medium → low，同优先级按工单编号升序。
 * 支持 sort = priority_desc | id_asc | created_desc，其它取值 422。
 * 分页 size 上限 20（超过即截断，不报错）；page 越界返回空列表，200。
 */
public class TicketQueryService {

    public static final Set<String> STATUSES = Set.of("open", "assigned", "working", "done");
    public static final Set<String> CATEGORIES = Set.of("plumbing", "electric", "door_window", "public");
    public static final Set<String> PRIORITIES = Set.of("high", "medium", "low");
    public static final Set<String> SORTS = Set.of("priority_desc", "id_asc", "created_desc");
    public static final int MAX_SIZE = 20;

    private static final Map<String, Integer> RANK = Map.of("high", 0, "medium", 1, "low", 2);

    public List<Ticket> filter(List<Ticket> all, String status, String category, String priority, String building) {
        if (status != null && !STATUSES.contains(status)) {
            throw new ApiException(422, "VALIDATION_FAILED", "未知的 status 取值：" + status);
        }
        if (category != null && !CATEGORIES.contains(category)) {
            throw new ApiException(422, "VALIDATION_FAILED", "未知的 category 取值：" + category);
        }
        if (priority != null && !PRIORITIES.contains(priority)) {
            throw new ApiException(422, "VALIDATION_FAILED", "未知的 priority 取值：" + priority);
        }
        return all.stream()
                .filter(t -> status == null || status.equals(t.status))
                .filter(t -> category == null || category.equals(t.category))
                .filter(t -> priority == null || priority.equals(t.priority))
                .filter(t -> building == null || building.equalsIgnoreCase(t.building))
                .collect(Collectors.toList());
    }

    public List<Ticket> sort(List<Ticket> items, String sort) {
        String mode = (sort == null || sort.isBlank()) ? "priority_desc" : sort;
        if (!SORTS.contains(mode)) {
            throw new ApiException(422, "VALIDATION_FAILED", "未知的 sort 取值：" + mode);
        }
        List<Ticket> copy = new ArrayList<>(items);
        if ("id_asc".equals(mode)) {
            copy.sort(Comparator.comparing(t -> t.id));
        } else if ("created_desc".equals(mode)) {
            copy.sort(Comparator.comparing((Ticket t) -> t.createdAt).reversed().thenComparing(t -> t.id));
        } else {
            copy.sort(Comparator.comparingInt((Ticket t) -> RANK.getOrDefault(t.priority, 9))
                    .thenComparing(t -> t.id));
        }
        return copy;
    }

    /** 返回 {page, size}，size 超过上限时截断。 */
    public int[] window(String pageRaw, String sizeRaw) {
        int page = parseInt(pageRaw, 0, "page");
        int size = parseInt(sizeRaw, 10, "size");
        if (page < 0) {
            throw new ApiException(422, "VALIDATION_FAILED", "page 必须 >= 0");
        }
        if (size < 1) {
            throw new ApiException(422, "VALIDATION_FAILED", "size 必须 >= 1");
        }
        if (size > MAX_SIZE) {
            size = MAX_SIZE;
        }
        return new int[]{page, size};
    }

    private int parseInt(String raw, int fallback, String field) {
        if (raw == null || raw.isBlank()) {
            return fallback;
        }
        try {
            return Integer.parseInt(raw.trim());
        } catch (NumberFormatException e) {
            throw new ApiException(422, "VALIDATION_FAILED", field + " 必须是整数：" + raw);
        }
    }
}
