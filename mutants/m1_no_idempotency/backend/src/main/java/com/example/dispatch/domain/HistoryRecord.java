package com.example.dispatch.domain;

/** 工单操作留痕：action = assign | status，value = 维修工编号或新状态。 */
public class HistoryRecord {
    public String id;
    public String action;
    public String value;
    public String at;

    public HistoryRecord() {
    }

    public HistoryRecord(String id, String action, String value, String at) {
        this.id = id;
        this.action = action;
        this.value = value;
        this.at = at;
    }
}
