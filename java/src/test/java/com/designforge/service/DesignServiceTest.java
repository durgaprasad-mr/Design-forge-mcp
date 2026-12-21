package com.designforge.service;

import com.designforge.model.DesignTask;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

class DesignServiceTest {

    @Test
    void createTaskDefaultsStatusToCreated() {
        DesignService service = new DesignService();
        DesignTask stored = service.createTask(
                new DesignTask("t1", "bracket", "mechanical", null, null, "step"));
        assertEquals("created", stored.status());
        assertTrue(service.getTask("t1").isPresent());
    }

    @Test
    void duplicateIdIsRejectedInsteadOfOverwriting() {
        DesignService service = new DesignService();
        service.createTask(new DesignTask("t1", "bracket", "mechanical", null, null, null));
        assertThrows(IllegalStateException.class, () -> service.createTask(
                new DesignTask("t1", "other", "mechanical", null, null, null)));
        assertEquals("bracket", service.getTask("t1").orElseThrow().projectName());
    }

    @Test
    void getAllTasksIsSortedById() {
        DesignService service = new DesignService();
        service.createTask(new DesignTask("b", "p2", "mechanical", null, null, null));
        service.createTask(new DesignTask("a", "p1", "mechanical", null, null, null));
        assertEquals("a", service.getAllTasks().get(0).id());
    }
}
