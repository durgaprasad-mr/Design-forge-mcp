package com.designforge.controller;

import com.designforge.model.DesignTask;
import com.designforge.service.DesignService;
import jakarta.validation.Valid;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/design")
public class DesignController {

    private final DesignService designService;

    public DesignController(DesignService designService) {
        this.designService = designService;
    }

    @GetMapping
    public List<DesignTask> getAllTasks() {
        return designService.getAllTasks();
    }

    @PostMapping
    public ResponseEntity<DesignTask> createTask(@Valid @RequestBody DesignTask task) {
        return ResponseEntity.status(HttpStatus.CREATED).body(designService.createTask(task));
    }

    @GetMapping("/{id}")
    public ResponseEntity<DesignTask> getTask(@PathVariable String id) {
        return ResponseEntity.of(designService.getTask(id));
    }

    @ExceptionHandler(IllegalStateException.class)
    public ResponseEntity<Map<String, String>> handleDuplicate(IllegalStateException ex) {
        return ResponseEntity.status(HttpStatus.CONFLICT).body(Map.of("error", ex.getMessage()));
    }
}
