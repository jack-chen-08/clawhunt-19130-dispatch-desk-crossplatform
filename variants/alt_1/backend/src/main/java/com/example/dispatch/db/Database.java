package com.example.dispatch.db;

import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.PreparedStatement;
import java.sql.SQLException;
import java.sql.Statement;

/**
 * H2 内存库单例：建表 + 灌入 40 条脱敏种子工单。
 * 种子口径（与 01_requirement/需求说明.md 第 4 节一致）：
 *   status  open 1..14 / assigned 15..26 / working 27..33 / done 34..40  → 14 / 12 / 7 / 7
 *   priority high = i%5==0（8 条）/ medium = 其余偶数（16 条）/ low = 其余奇数（16 条）
 *   WO-005 与 WO-010 为超长标题（用来暴露不换行溢出）
 */
public final class Database {

    private static Database INSTANCE;

    private final String url = "jdbc:h2:mem:dispatch;DB_CLOSE_DELAY=-1;DB_CLOSE_ON_EXIT=FALSE;MODE=MySQL";

    private static final String[][] TEMPLATES = {
            {"plumbing", "水龙头漏水"},
            {"plumbing", "下水管道堵塞"},
            {"plumbing", "卫生间下水返味"},
            {"plumbing", "厨房水管渗水"},
            {"electric", "楼道照明灯不亮"},
            {"electric", "配电箱跳闸"},
            {"electric", "插座无电"},
            {"electric", "楼道感应灯失灵"},
            {"door_window", "单元门闭门器损坏"},
            {"door_window", "楼道窗玻璃破损"},
            {"door_window", "入户门锁芯卡顿"},
            {"door_window", "阳台窗关不严"},
            {"public", "电梯按键失灵"},
            {"public", "楼道堆放杂物清理"},
            {"public", "垃圾分类点标识脱落"},
            {"public", "儿童游乐设施螺丝松动"}
    };

    private static final String LONG_SUFFIX =
            "（含现场复核、标识补打与验收拍照留档，需两名维修工协同完成并按楼栋顺序逐层排查）";

    private Database() {
    }

    public static synchronized Database get() {
        if (INSTANCE == null) {
            Database db = new Database();
            db.init();
            INSTANCE = db;
        }
        return INSTANCE;
    }

    public Connection open() throws SQLException {
        return DriverManager.getConnection(url, "sa", "");
    }

    private void init() {
        try (Connection c = open(); Statement st = c.createStatement()) {
            st.execute("CREATE TABLE ticket ("
                    + "id VARCHAR(16) PRIMARY KEY,"
                    + "title VARCHAR(400) NOT NULL,"
                    + "category VARCHAR(32) NOT NULL,"
                    + "priority VARCHAR(16) NOT NULL,"
                    + "status VARCHAR(16) NOT NULL,"
                    + "assignee VARCHAR(16),"
                    + "building VARCHAR(8) NOT NULL,"
                    + "unit VARCHAR(8) NOT NULL,"
                    + "created_at VARCHAR(32) NOT NULL,"
                    + "updated_at VARCHAR(32) NOT NULL)");
            st.execute("CREATE TABLE history ("
                    + "id VARCHAR(24) PRIMARY KEY,"
                    + "ticket_id VARCHAR(16) NOT NULL,"
                    + "act VARCHAR(16) NOT NULL,"
                    + "rec_value VARCHAR(64) NOT NULL,"
                    + "rec_at VARCHAR(32) NOT NULL)");
            seed(c);
        } catch (SQLException e) {
            throw new IllegalStateException("H2 init failed: " + e.getMessage(), e);
        }
    }

    private void seed(Connection c) throws SQLException {
        int recordSeq = 0;
        try (PreparedStatement ps = c.prepareStatement(
                "INSERT INTO ticket VALUES (?,?,?,?,?,?,?,?,?,?)");
             PreparedStatement pr = c.prepareStatement(
                     "INSERT INTO history VALUES (?,?,?,?,?)")) {
            for (int i = 1; i <= 40; i++) {
                String id = String.format("WO-%03d", i);
                String[] tpl = TEMPLATES[(i - 1) % TEMPLATES.length];
                String building = "B" + (((i - 1) % 5) + 1);
                String unit = "U" + (((i - 1) % 3) + 1);
                String title = building.substring(1) + "号楼" + unit.substring(1) + "单元" + tpl[1];
                if (i == 5 || i == 10) {
                    title = title + LONG_SUFFIX;
                }
                String priority = (i % 5 == 0) ? "high" : (i % 2 == 0 ? "medium" : "low");
                String status;
                if (i <= 14) {
                    status = "open";
                } else if (i <= 26) {
                    status = "assigned";
                } else if (i <= 33) {
                    status = "working";
                } else {
                    status = "done";
                }
                String assignee = "open".equals(status) ? null : String.format("W-%02d", (i % 9) + 1);
                String createdAt = String.format("2026-12-%02dT%02d:00:00Z", 1 + (i - 1) / 4, 8 + (i % 8));

                ps.setString(1, id);
                ps.setString(2, title);
                ps.setString(3, tpl[0]);
                ps.setString(4, priority);
                ps.setString(5, status);
                ps.setString(6, assignee);
                ps.setString(7, building);
                ps.setString(8, unit);
                ps.setString(9, createdAt);
                ps.setString(10, createdAt);
                ps.addBatch();

                if (!"open".equals(status)) {
                    recordSeq++;
                    pr.setString(1, String.format("R-%04d", recordSeq));
                    pr.setString(2, id);
                    pr.setString(3, "assign");
                    pr.setString(4, assignee);
                    pr.setString(5, createdAt);
                    pr.addBatch();
                }
            }
            ps.executeBatch();
            pr.executeBatch();
        }
    }

    /** 供仓库层初始化记录流水号。 */
    public int countHistory() {
        try (Connection c = open();
             Statement st = c.createStatement();
             java.sql.ResultSet rs = st.executeQuery("SELECT COUNT(*) FROM history")) {
            rs.next();
            return rs.getInt(1);
        } catch (SQLException e) {
            throw new IllegalStateException(e);
        }
    }
}
