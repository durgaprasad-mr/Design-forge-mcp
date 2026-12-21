package com.designforge.service;

import com.designforge.model.DesignTask;
import org.springframework.stereotype.Service;

import java.util.Comparator;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.concurrent.ConcurrentHashMap;

@Service
public class DesignService {
    private final Map<String, DesignTask> tasks = new ConcurrentHashMap<>();

    public List<DesignTask> getAllTasks() {
        return tasks.values().stream()
                .sorted(Comparator.comparing(DesignTask::id))
                .toList();
    }

    /**
     * Stores a new task. A missing status defaults to "created".
     *
     * @throws IllegalStateException if a task with the same id already exists,
     *                               instead of silently overwriting it
     */
    public DesignTask createTask(DesignTask task) {
        DesignTask stored = (task.status() == null || task.status().isBlank())
                ? new DesignTask(task.id(), task.projectName(), task.designType(),
                        "created", task.owner(), task.exportFormat())
                : task;
        if (tasks.putIfAbsent(stored.id(), stored) != null) {
            throw new IllegalStateException("A design task with id '" + stored.id() + "' already exists");
        }
        return stored;
    }

    public Optional<DesignTask> getTask(String id) {
        return Optional.ofNullable(tasks.get(id));
    }
}
