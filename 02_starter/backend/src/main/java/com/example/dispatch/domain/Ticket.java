package com.example.dispatch.domain;

import com.fasterxml.jackson.annotation.JsonInclude;

import java.util.List;

/** 工单。列表接口不下发 records（NON_NULL 过滤掉）。 */
@JsonInclude(JsonInclude.Include.NON_NULL)
public class Ticket {
    public String id;
    public String title;
    public String category;
    public String priority;
    public String status;
    public String assignee;
    public String building;
    public String unit;
    public String createdAt;
    public String updatedAt;
    public List<HistoryRecord> records;
}
