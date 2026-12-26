package com.example.dispatch.service;

import com.example.dispatch.domain.Ticket;
import com.example.dispatch.web.ApiException;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

/**
 * alt_2 独立写法：白名单用 List.contains、排序用 Arrays.sort + 索引秩表，
 * 行为与 03_reference 完全一致（同一批 422 校验、同一套排序规则、同样的 size 上限）。
 */
public class TicketQueryService {

    public static final List<String> STATUSES = Arrays.asList("open", "assigned", "working", "done");
    public static final List<String> CATEGORIES = Arrays.asList("plumbing", "electric", "door_window", "public");
    public static final List<String> PRIORITIES = Arrays.asList("high", "medium", "low");
    public static final List<String> SORTS = Arrays.asList("priority_desc", "id_asc", "created_desc");
    public static final int MAX_SIZE = 20;
    private static final List<String> RANK_ORDER = Arrays.asList("high", "medium", "low");

    private static void requireIn(List<String> allow, String value, String field) {
        if (value != null && !allow.contains(value)) {
            throw new ApiException(422, "VALIDATION_FAILED", "未知的 " + field + " 取值：" + value);
        }
    }

    public List<Ticket> filter(List<Ticket> all, String status, String category, String priority, String building) {
        requireIn(STATUSES, status, "status");
        requireIn(CATEGORIES, category, "category");
        requireIn(PRIORITIES, priority, "priority");
        List<Ticket> out = new ArrayList<>();
        for (Ticket t : all) {
            if (status != null && !status.equals(t.status)) {
                continue;
            }
            if (category != null && !category.equals(t.category)) {
                continue;
            }
            if (priority != null && !priority.equals(t.priority)) {
                continue;
            }
            if (building != null && !building.equalsIgnoreCase(t.building)) {
                continue;
            }
            out.add(t);
        }
        return out;
    }

    public List<Ticket> sort(List<Ticket> items, String sort) {
        String mode = (sort == null || sort.isBlank()) ? "priority_desc" : sort;
        requireIn(SORTS, mode, "sort");
        Ticket[] arr = items.toArray(new Ticket[0]);
        Arrays.sort(arr, (a, b) -> {
            if ("id_asc".equals(mode)) {
                return a.id.compareTo(b.id);
            }
            if ("created_desc".equals(mode)) {
                int c = b.createdAt.compareTo(a.createdAt);
                return c != 0 ? c : a.id.compareTo(b.id);
            }
            int ra = RANK_ORDER.indexOf(a.priority);
            int rb = RANK_ORDER.indexOf(b.priority);
            if (ra < 0) {
                ra = 99;
            }
            if (rb < 0) {
                rb = 99;
            }
            return ra != rb ? Integer.compare(ra, rb) : a.id.compareTo(b.id);
        });
        return new ArrayList<>(Arrays.asList(arr));
    }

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
