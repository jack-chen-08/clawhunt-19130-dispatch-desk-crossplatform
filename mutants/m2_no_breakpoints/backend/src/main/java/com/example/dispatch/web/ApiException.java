package com.example.dispatch.web;

/** 业务异常：status 即 HTTP 状态码，code 进入统一错误信封。 */
public class ApiException extends RuntimeException {
    public final int status;
    public final String code;
    public final Object details;

    public ApiException(int status, String code, String message) {
        this(status, code, message, null);
    }

    public ApiException(int status, String code, String message, Object details) {
        super(message);
        this.status = status;
        this.code = code;
        this.details = details;
    }
}
