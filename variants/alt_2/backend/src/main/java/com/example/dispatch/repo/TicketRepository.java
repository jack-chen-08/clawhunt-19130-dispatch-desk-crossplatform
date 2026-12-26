package com.example.dispatch.repo;

import com.example.dispatch.db.Database;
import com.example.dispatch.domain.HistoryRecord;
import com.example.dispatch.domain.Ticket;

import java.sql.Connection;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.atomic.AtomicInteger;

public class TicketRepository {

    private static final String COLS =
            "id,title,category,priority,status,assignee,building,unit,created_at,updated_at";

    private final Database db;
    private final AtomicInteger recordSeq;

    public TicketRepository(Database db) {
        this.db = db;
        this.recordSeq = new AtomicInteger(db.countHistory());
    }

    public List<Ticket> all() {
        List<Ticket> out = new ArrayList<>();
        try (Connection c = db.open();
             PreparedStatement ps = c.prepareStatement("SELECT " + COLS + " FROM ticket ORDER BY id");
             ResultSet rs = ps.executeQuery()) {
            while (rs.next()) {
                out.add(map(rs));
            }
        } catch (SQLException e) {
            throw new IllegalStateException(e);
        }
        return out;
    }

    public Ticket findById(String id) {
        try (Connection c = db.open();
             PreparedStatement ps = c.prepareStatement("SELECT " + COLS + " FROM ticket WHERE id = ?")) {
            ps.setString(1, id);
            try (ResultSet rs = ps.executeQuery()) {
                return rs.next() ? map(rs) : null;
            }
        } catch (SQLException e) {
            throw new IllegalStateException(e);
        }
    }

    public void update(String id, String status, String assignee, String updatedAt) {
        try (Connection c = db.open();
             PreparedStatement ps = c.prepareStatement(
                     "UPDATE ticket SET status = ?, assignee = ?, updated_at = ? WHERE id = ?")) {
            ps.setString(1, status);
            ps.setString(2, assignee);
            ps.setString(3, updatedAt);
            ps.setString(4, id);
            ps.executeUpdate();
        } catch (SQLException e) {
            throw new IllegalStateException(e);
        }
    }

    public List<HistoryRecord> recordsOf(String ticketId) {
        List<HistoryRecord> out = new ArrayList<>();
        try (Connection c = db.open();
             PreparedStatement ps = c.prepareStatement(
                     "SELECT id,act,rec_value,rec_at FROM history WHERE ticket_id = ? ORDER BY id")) {
            ps.setString(1, ticketId);
            try (ResultSet rs = ps.executeQuery()) {
                while (rs.next()) {
                    out.add(new HistoryRecord(rs.getString(1), rs.getString(2), rs.getString(3), rs.getString(4)));
                }
            }
        } catch (SQLException e) {
            throw new IllegalStateException(e);
        }
        return out;
    }

    public void appendHistory(String ticketId, String action, String value, String at) {
        String id = String.format("R-%04d", recordSeq.incrementAndGet());
        try (Connection c = db.open();
             PreparedStatement ps = c.prepareStatement("INSERT INTO history VALUES (?,?,?,?,?)")) {
            ps.setString(1, id);
            ps.setString(2, ticketId);
            ps.setString(3, action);
            ps.setString(4, value);
            ps.setString(5, at);
            ps.executeUpdate();
        } catch (SQLException e) {
            throw new IllegalStateException(e);
        }
    }

    private Ticket map(ResultSet rs) throws SQLException {
        Ticket t = new Ticket();
        t.id = rs.getString("id");
        t.title = rs.getString("title");
        t.category = rs.getString("category");
        t.priority = rs.getString("priority");
        t.status = rs.getString("status");
        t.assignee = rs.getString("assignee");
        t.building = rs.getString("building");
        t.unit = rs.getString("unit");
        t.createdAt = rs.getString("created_at");
        t.updatedAt = rs.getString("updated_at");
        return t;
    }
}
