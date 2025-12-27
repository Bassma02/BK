// ===== CONFIGURATION =====
const BACKEND_URL = 'http://localhost:8000';
const API_PREFIX = '/api/v1';

// ===== DOM ELEMENTS =====
const healthBtn = document.getElementById('healthBtn');
const validateBtn = document.getElementById('validateBtn');
const analyzeBtn = document.getElementById('analyzeBtn');
const fileInput = document.getElementById('fileInput');
const fileInfo = document.getElementById('fileInfo');
const healthResult = document.getElementById('healthResult');
const validateResult = document.getElementById('validateResult');
const analyzeResult = document.getElementById('analyzeResult');

// Form inputs
const validateHeight = document.getElementById('validateHeight');
const heightCm = document.getElementById('heightCm');
const weightKg = document.getElementById('weightKg');
const age = document.getElementById('age');
const gender = document.getElementById('gender');
const goal = document.getElementById('goal');

// Recommendations inputs
const recMorphology = document.getElementById('recMorphology');
const recGoal = document.getElementById('recGoal');
const recLevel = document.getElementById('recLevel');
const recEquipment = document.getElementById('recEquipment');
const recLimit = document.getElementById('recLimit');
const recommendBtn = document.getElementById('recommendBtn');
const autoFillRecBtn = document.getElementById('autoFillRecBtn');
const recommendResult = document.getElementById('recommendResult');

// Program inputs
const progSex = document.getElementById('progSex');
const progAge = document.getElementById('progAge');
const progHeight = document.getElementById('progHeight');
const progWeight = document.getElementById('progWeight');
const progFitnessLevel = document.getElementById('progFitnessLevel');
const progMainGoal = document.getElementById('progMainGoal');
const progMorphology = document.getElementById('progMorphology');
const progSessionsPerWeek = document.getElementById('progSessionsPerWeek');
const progMinutesPerSession = document.getElementById('progMinutesPerSession');
const progEquipment = document.getElementById('progEquipment');
const progInjuries = document.getElementById('progInjuries');
const generateProgramBtn = document.getElementById('generateProgramBtn');
const autoFillProgBtn = document.getElementById('autoFillProgBtn');
const programResult = document.getElementById('programResult');

// Exercises test inputs
const testExercisesBtn = document.getElementById('testExercisesBtn');
const exLimit = document.getElementById('exLimit');
const exTarget = document.getElementById('exTarget');
const exercisesResult = document.getElementById('exercisesResult');

// Store last analyze result
let lastAnalyzeResult = null;

// ===== FILE INPUT HANDLER =====
fileInput.addEventListener('change', (e) => {
    const file = e.target.files[0];
    if (file) {
        fileInfo.innerHTML = `
            <span class="file-name">📄 ${file.name}</span>
            <span class="file-size">(${(file.size / 1024).toFixed(2)} KB)</span>
        `;
        validateBtn.disabled = false;
        analyzeBtn.disabled = false;
    } else {
        fileInfo.innerHTML = '';
        validateBtn.disabled = true;
        analyzeBtn.disabled = true;
    }
});

// ===== UTILITY FUNCTIONS =====
function formatJSON(obj) {
    return JSON.stringify(obj, null, 2);
}

function showLoading(element) {
    element.innerHTML = '<div class="loading">⏳ Loading...</div>';
}

function showError(element, message, statusCode = null) {
    const statusText = statusCode ? ` <span class="status-code status-error">HTTP ${statusCode}</span>` : '';
    element.innerHTML = `
        <div class="error">
            ❌ FAIL${statusText}
            <pre>${message}</pre>
        </div>
    `;
}

function showSuccess(element, data, statusCode = null) {
    const statusText = statusCode ? ` <span class="status-code status-success">HTTP ${statusCode}</span>` : '';
    
    let htmlContent = `<div class="success">✅ OK${statusText}</div>`;
    
    // Add image previews for recommendations
    if (data.recommendations && Array.isArray(data.recommendations)) {
        htmlContent += '<div class="exercise-images"><h4>📸 Exercise Images:</h4>';
        data.recommendations.forEach((rec, idx) => {
            if (rec.exercise && rec.exercise.mediaUrl) {
                htmlContent += `
                    <div class="exercise-preview">
                        <strong>${rec.exercise.name || `Exercise ${idx + 1}`}</strong>
                        <img src="${rec.exercise.mediaUrl}" alt="${rec.exercise.name}" 
                             onerror="this.style.display='none'" 
                             style="max-width: 150px; max-height: 150px; margin: 5px; border: 1px solid #ddd; border-radius: 4px;">
                        <small>Target: ${rec.exercise.target || 'N/A'}</small>
                        <small style="font-size: 0.7em; color: #666;">mediaUrl: ${rec.exercise.mediaUrl.substring(0, 50)}...</small>
                    </div>
                `;
            }
        });
        htmlContent += '</div>';
    }
    
    // Add image previews for exercises list
    if (data.exercises && Array.isArray(data.exercises)) {
        htmlContent += '<div class="exercise-images"><h4>📸 Exercise Images:</h4>';
        data.exercises.forEach((ex, idx) => {
            if (ex.mediaUrl) {
                htmlContent += `
                    <div class="exercise-preview">
                        <strong>${ex.name || `Exercise ${idx + 1}`}</strong>
                        <img src="${ex.mediaUrl}" alt="${ex.name}" 
                             onerror="this.style.display='none'" 
                             style="max-width: 150px; max-height: 150px; margin: 5px; border: 1px solid #ddd; border-radius: 4px;">
                        <small>Target: ${ex.target || 'N/A'}</small>
                        <small style="font-size: 0.7em; color: #666;">mediaUrl: ${ex.mediaUrl.substring(0, 50)}...</small>
                    </div>
                `;
            }
        });
        htmlContent += '</div>';
    }
    
    // Add program exercise images
    if (data.program && data.program.week_plan && Array.isArray(data.program.week_plan)) {
        htmlContent += '<div class="program-exercises"><h4>📸 Program Exercise Images:</h4>';
        data.program.week_plan.forEach((session, sessionIdx) => {
            htmlContent += `<h5>Session ${sessionIdx + 1} (Day ${session.day}) - ${session.session_type || 'mixed'}</h5>`;
            
            if (session.main_workout && Array.isArray(session.main_workout)) {
                session.main_workout.forEach((ex, exIdx) => {
                    if (ex.mediaUrl) {
                        htmlContent += `
                            <div class="exercise-preview">
                                <strong>${ex.exercise_name || `Exercise ${exIdx + 1}`}</strong>
                                <img src="${ex.mediaUrl}" alt="${ex.exercise_name}" 
                                     onerror="this.style.display='none'" 
                                     style="max-width: 120px; max-height: 120px; margin: 5px; border: 1px solid #ddd; border-radius: 4px;">
                                <small>${ex.sets ? `${ex.sets}x${ex.reps}` : ex.duration_seconds ? `${ex.duration_seconds}s` : ''}</small>
                            </div>
                        `;
                    }
                });
            }
        });
        htmlContent += '</div>';
    }
    
    // Always show full JSON
    htmlContent += `<pre>${formatJSON(data)}</pre>`;
    
    element.innerHTML = `<div class="success">${htmlContent}</div>`;
}

// ===== HEALTH CHECK =====
healthBtn.addEventListener('click', async () => {
    showLoading(healthResult);
    
    try {
        const response = await fetch(`${BACKEND_URL}${API_PREFIX}/health`);
        const data = await response.json();
        
        if (response.ok) {
            showSuccess(healthResult, data, response.status);
        } else {
            showError(healthResult, formatJSON(data), response.status);
        }
    } catch (error) {
        showError(healthResult, error.message);
    }
});

// ===== VALIDATE PHOTO =====
validateBtn.addEventListener('click', async () => {
    const file = fileInput.files[0];
    if (!file) {
        validateResult.innerHTML = '<div class="error">⚠️ Please select a file first</div>';
        return;
    }

    showLoading(validateResult);

    try {
        const formData = new FormData();
        formData.append('image', file);  // Backend expects 'image' field
        
        // Optional height_cm
        const heightValue = validateHeight.value.trim();
        if (heightValue) {
            formData.append('height_cm', parseFloat(heightValue));
        }

        const response = await fetch(`${BACKEND_URL}${API_PREFIX}/analysis/validate-photo`, {
            method: 'POST',
            body: formData
        });

        const data = await response.json();

        if (response.ok) {
            showSuccess(validateResult, data, response.status);
        } else {
            showError(validateResult, formatJSON(data), response.status);
        }
    } catch (error) {
        showError(validateResult, error.message);
    }
});

// ===== ANALYZE =====
analyzeBtn.addEventListener('click', async () => {
    const file = fileInput.files[0];
    if (!file) {
        analyzeResult.innerHTML = '<div class="error">⚠️ Please select a file first</div>';
        return;
    }

    // Validate required fields
    const heightValue = heightCm.value.trim();
    const weightValue = weightKg.value.trim();
    
    if (!heightValue || !weightValue) {
        analyzeResult.innerHTML = '<div class="error">⚠️ Height and Weight are required</div>';
        return;
    }

    const heightNum = parseFloat(heightValue);
    const weightNum = parseFloat(weightValue);
    
    if (isNaN(heightNum) || heightNum <= 0) {
        analyzeResult.innerHTML = '<div class="error">⚠️ Height must be a positive number</div>';
        return;
    }
    
    if (isNaN(weightNum) || weightNum <= 0) {
        analyzeResult.innerHTML = '<div class="error">⚠️ Weight must be a positive number</div>';
        return;
    }

    showLoading(analyzeResult);

    try {
        const formData = new FormData();
        formData.append('image', file);  // Backend expects 'image' field
        
        // Required parameters
        formData.append('height_cm', heightNum);
        formData.append('weight_kg', weightNum);
        
        // Optional parameters
        const ageValue = age.value.trim();
        if (ageValue) {
            const ageNum = parseInt(ageValue);
            if (!isNaN(ageNum) && ageNum > 0) {
                formData.append('age', ageNum);
            }
        }
        
        const genderValue = gender.value.trim();
        if (genderValue) {
            formData.append('gender', genderValue);
        }
        
        const goalValue = goal.value.trim();
        if (goalValue) {
            formData.append('goal', goalValue);
        }

        const response = await fetch(`${BACKEND_URL}${API_PREFIX}/analysis/analyze`, {
            method: 'POST',
            body: formData
        });

        const data = await response.json();

        if (response.ok) {
            showSuccess(analyzeResult, data, response.status);
            // Store result for auto-fill
            lastAnalyzeResult = data;
            // Show auto-fill buttons
            autoFillRecBtn.style.display = 'inline-block';
            autoFillProgBtn.style.display = 'inline-block';
            
            // Auto-fill recommendations if morphology available
            if (data.morphology && data.morphology.type) {
                recMorphology.value = data.morphology.type;
            }
        } else {
            showError(analyzeResult, formatJSON(data), response.status);
        }
    } catch (error) {
        showError(analyzeResult, error.message);
    }
});

// ===== AUTO-FILL FROM ANALYZE =====
autoFillRecBtn.addEventListener('click', () => {
    if (!lastAnalyzeResult) return;
    
    if (lastAnalyzeResult.morphology && lastAnalyzeResult.morphology.type) {
        recMorphology.value = lastAnalyzeResult.morphology.type;
    }
    if (lastAnalyzeResult.insights && lastAnalyzeResult.insights.goal) {
        recGoal.value = lastAnalyzeResult.insights.goal;
    }
});

autoFillProgBtn.addEventListener('click', () => {
    if (!lastAnalyzeResult) return;
    
    // Fill from analyze result
    if (heightCm.value) progHeight.value = heightCm.value;
    if (weightKg.value) progWeight.value = weightKg.value;
    if (age.value) progAge.value = age.value;
    if (gender.value) progSex.value = gender.value;
    if (goal.value) {
        // Map goal to main_goal
        const goalMap = {
            'weight_loss': 'fat_loss',
            'muscle_gain': 'muscle_gain',
            'maintenance': 'health',
            'endurance': 'health'
        };
        progMainGoal.value = goalMap[goal.value] || 'health';
    }
    if (lastAnalyzeResult.morphology && lastAnalyzeResult.morphology.type) {
        progMorphology.value = lastAnalyzeResult.morphology.type;
    }
});

// ===== RECOMMENDATIONS =====
recommendBtn.addEventListener('click', async () => {
    const morphology = recMorphology.value.trim();
    
    if (!morphology) {
        recommendResult.innerHTML = '<div class="error">⚠️ Morphology is required</div>';
        return;
    }

    showLoading(recommendResult);

    try {
        const params = new URLSearchParams();
        params.append('morphology', morphology);
        
        if (recGoal.value) params.append('goal', recGoal.value);
        if (recLevel.value) params.append('user_level', recLevel.value);
        if (recEquipment.value) params.append('equipment', recEquipment.value);
        if (recLimit.value) params.append('limit', recLimit.value);

        const response = await fetch(`${BACKEND_URL}${API_PREFIX}/recommendations?${params.toString()}`);
        const data = await response.json();

        if (response.ok) {
            showSuccess(recommendResult, data, response.status);
        } else {
            showError(recommendResult, formatJSON(data), response.status);
        }
    } catch (error) {
        showError(recommendResult, error.message);
    }
});

// ===== GENERATE PROGRAM =====
generateProgramBtn.addEventListener('click', async () => {
    // Validate required fields
    const requiredFields = {
        sex: progSex.value.trim(),
        age: progAge.value.trim(),
        height: progHeight.value.trim(),
        weight: progWeight.value.trim(),
        fitnessLevel: progFitnessLevel.value.trim(),
        mainGoal: progMainGoal.value.trim(),
        morphology: progMorphology.value.trim(),
        sessionsPerWeek: progSessionsPerWeek.value.trim(),
        minutesPerSession: progMinutesPerSession.value.trim(),
        equipment: progEquipment.value.trim()
    };

    const missing = Object.entries(requiredFields)
        .filter(([key, value]) => !value)
        .map(([key]) => key);

    if (missing.length > 0) {
        programResult.innerHTML = `<div class="error">⚠️ Missing required fields: ${missing.join(', ')}</div>`;
        return;
    }

    // Validate numbers
    const ageNum = parseInt(requiredFields.age);
    const heightNum = parseFloat(requiredFields.height);
    const weightNum = parseFloat(requiredFields.weight);
    const sessionsNum = parseInt(requiredFields.sessionsPerWeek);
    const minutesNum = parseInt(requiredFields.minutesPerSession);

    if (isNaN(ageNum) || ageNum <= 0 || ageNum > 120) {
        programResult.innerHTML = '<div class="error">⚠️ Age must be between 1 and 120</div>';
        return;
    }

    if (isNaN(heightNum) || heightNum <= 0) {
        programResult.innerHTML = '<div class="error">⚠️ Height must be a positive number</div>';
        return;
    }

    if (isNaN(weightNum) || weightNum <= 0) {
        programResult.innerHTML = '<div class="error">⚠️ Weight must be a positive number</div>';
        return;
    }

    if (sessionsNum < 2 || sessionsNum > 6) {
        programResult.innerHTML = '<div class="error">⚠️ Sessions per week must be between 2 and 6</div>';
        return;
    }

    if (minutesNum < 20 || minutesNum > 90) {
        programResult.innerHTML = '<div class="error">⚠️ Minutes per session must be between 20 and 90</div>';
        return;
    }

    showLoading(programResult);

    try {
        // Calculate BMI
        const heightM = heightNum / 100;
        const bmi = weightNum / (heightM * heightM);
        let bmiCategory = 'normal';
        if (bmi < 18.5) bmiCategory = 'underweight';
        else if (bmi < 25) bmiCategory = 'normal';
        else if (bmi < 30) bmiCategory = 'overweight';
        else bmiCategory = 'obese';

        // Parse injuries
        const injuries = requiredFields.injuries
            ? requiredFields.injuries.split(',').map(i => i.trim()).filter(i => i)
            : [];

        const requestBody = {
            profile: {
                sex: requiredFields.sex,
                age: ageNum,
                height_cm: heightNum,
                weight_kg: weightNum,
                fitness_level: requiredFields.fitnessLevel,
                main_goal: requiredFields.mainGoal,
                injuries: injuries,
                availability: {
                    sessions_per_week: sessionsNum,
                    minutes_per_session: minutesNum
                },
                equipment_available: requiredFields.equipment
            },
            morphology: {
                type: requiredFields.morphology,
                confidence: lastAnalyzeResult?.morphology?.confidence || 'medium',
                confidence_numeric: lastAnalyzeResult?.morphology?.confidence_numeric || 0.7
            },
            bmi_info: {
                bmi: parseFloat(bmi.toFixed(2)),
                category: bmiCategory
            }
        };

        const response = await fetch(`${BACKEND_URL}${API_PREFIX}/programs/generate`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(requestBody)
        });

        const data = await response.json();

        if (response.ok) {
            showSuccess(programResult, data, response.status);
        } else {
            showError(programResult, formatJSON(data), response.status);
        }
    } catch (error) {
        showError(programResult, error.message);
    }
});

// ===== TEST EXERCISES ENDPOINT =====
testExercisesBtn.addEventListener('click', async () => {
    showLoading(exercisesResult);

    try {
        const params = new URLSearchParams();
        if (exLimit.value) params.append('limit', exLimit.value);
        if (exTarget.value) params.append('target', exTarget.value);

        const response = await fetch(`${BACKEND_URL}${API_PREFIX}/exercises?${params.toString()}`);
        const data = await response.json();

        if (response.ok) {
            showSuccess(exercisesResult, data, response.status);
        } else {
            showError(exercisesResult, formatJSON(data), response.status);
        }
    } catch (error) {
        showError(exercisesResult, error.message);
    }
});

