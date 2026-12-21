package com.designforge.model;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;

public record DesignTask(
        @NotBlank String id,
        @NotBlank String projectName,
        @NotBlank String designType,
        String status,
        String owner,
        @Pattern(regexp = "(?i)step|stl|obj|png",
                message = "exportFormat must be one of step, stl, obj, png")
        String exportFormat
) {
}
