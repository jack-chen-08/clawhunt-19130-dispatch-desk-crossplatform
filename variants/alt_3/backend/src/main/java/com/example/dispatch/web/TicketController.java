package com.example.dispatch.web;

import com.example.dispatch.db.Database;
import com.example.dispatch.domain.Ticket;
import com.example.dispatch.repo.TicketRepository;
import com.example.dispatch.service.Fingerprints;
import com.example.dispatch.service.IdempotencyService;
import com.example.dispatch.service.StatsService;
import com.example.dispatch.service.TicketQueryService;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.time.Instant;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

@RestController
public class TicketController {

    private final TicketRepository repo = new TicketRepository(Database.get());
    private final TicketQueryService query = new TicketQueryService();
    private final StatsService stats = new StatsService();
    private final IdempotencyService idem = new IdempotencyService();

    @GetMapping("/api/health")
    public Map<String, Object> health() {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("ok", true);
        out.put("status", "ok");
        out.put("service", "dispatch-desk-api");
        out.put("ticketCount", repo.all().size());
        return out;
    }

    @GetMapping("/api/tickets")
    public Map<String, Object> list(@RequestParam(required = false) String status,
                                   @RequestParam(required = false) String category,
                                   @RequestParam(required = false) String priority,
                                   @RequestParam(required = false) String building,
                                   @RequestParam(required = false) String page,
                                   @RequestParam(required = false) String size,
                                   @RequestParam(required = false) String sort) {
        List<Ticket> ordered = query.sort(query.filter(repo.all(), status, category, priority, building), sort);
        int[] w = query.window(page, size);
        int p = w[0];
        int s = w[1];
        int from = Math.min(ordered.size(), p * s);
        int to = Math.min(ordered.size(), from + s);
        List<Ticket> slice = new ArrayList<>(ordered.subList(from, to));

        Map<String, Object> out = new LinkedHashMap<>();
        out.put("items", slice);
        out.put("page", p);
        out.put("size", s);
        out.put("total", ordered.size());
        out.put("totalPages", ordered.isEmpty() ? 0 : (ordered.size() + s - 1) / s);
        return out;
    }

    @GetMapping("/api/tickets/{id}")
    public Ticket detail(@PathVariable String id) {
        Ticket t = repo.findById(id);
        if (t == null) {
            throw new ApiException(404, "NOT_FOUND", "工单不存在：" + id);
        }
        t.records = repo.recordsOf(id);
        return t;
    }

    @PostMapping("/api/tickets/{id}/assign")
    public synchronized Ticket assign(@PathVariable String id,
                         @RequestBody(required = false) Map<String, Object> body,
                         @RequestHeader(value = "Idempotency-Key", required = false) String key) {
        String assignee = text(body, "assignee");
        String fingerprint = Fingerprints.of("assign", id, assignee);
        Ticket replay = idem.lookup(key, fingerprint);
        if (replay != null) {
            return replay;
        }
        Ticket t = repo.findById(id);
        if (t == null) {
            throw new ApiException(404, "NOT_FOUND", "工单不存在：" + id);
        }
        if ("done".equals(t.status)) {
            throw new ApiException(409, "TICKET_CLOSED", "工单已完成，不能改派：" + id);
        }
        if (!assignee.matches("W-\\d{2}")) {
            throw new ApiException(422, "VALIDATION_FAILED", "assignee 必须形如 W-01 的维修工编号");
        }
        String now = Instant.now().toString();
        repo.update(id, "assigned", assignee, now);
        repo.appendHistory(id, "assign", assignee, now);
        Ticket updated = repo.findById(id);
        updated.records = repo.recordsOf(id);
        idem.store(key, fingerprint, updated);
        return updated;
    }

    @PostMapping("/api/tickets/{id}/status")
    public synchronized Ticket changeStatus(@PathVariable String id,
                               @RequestBody(required = false) Map<String, Object> body,
                               @RequestHeader(value = "Idempotency-Key", required = false) String key) {
        String next = text(body, "status");
        String fingerprint = Fingerprints.of("status", id, next);
        Ticket replay = idem.lookup(key, fingerprint);
        if (replay != null) {
            return replay;
        }
        Ticket t = repo.findById(id);
        if (t == null) {
            throw new ApiException(404, "NOT_FOUND", "工单不存在：" + id);
        }
        if (!TicketQueryService.STATUSES.contains(next)) {
            throw new ApiException(422, "VALIDATION_FAILED", "未知的 status 取值：" + next);
        }
        boolean allowed = ("assigned".equals(t.status) && "working".equals(next))
                || ("working".equals(t.status) && "done".equals(next));
        if (!allowed) {
            throw new ApiException(409, "INVALID_TRANSITION",
                    "不允许从 " + t.status + " 流转到 " + next);
        }
        String now = Instant.now().toString();
        repo.update(id, next, t.assignee, now);
        repo.appendHistory(id, "status", next, now);
        Ticket updated = repo.findById(id);
        updated.records = repo.recordsOf(id);
        idem.store(key, fingerprint, updated);
        return updated;
    }

    @GetMapping("/api/stats")
    public Map<String, Object> stats() {
        return stats.compute(repo.all());
    }

    private String text(Map<String, Object> body, String field) {
        if (body == null) {
            return "";
        }
        Object v = body.get(field);
        return v == null ? "" : String.valueOf(v).trim();
    }
}
