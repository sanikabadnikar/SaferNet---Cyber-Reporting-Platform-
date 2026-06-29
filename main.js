// SIT Anti-Ragging Reporting System - Frontend Controller

document.addEventListener('DOMContentLoaded', function() {
    // 1. Light / Dark Mode Toggle
    const themeToggle = document.getElementById('theme-toggle-chk');
    const currentTheme = localStorage.getItem('theme') || 'light';
    
    // Set initial theme
    if (currentTheme === 'dark') {
        document.documentElement.setAttribute('data-theme', 'dark');
        if (themeToggle) themeToggle.checked = true;
    } else {
        document.documentElement.setAttribute('data-theme', 'light');
        if (themeToggle) themeToggle.checked = false;
    }

    if (themeToggle) {
        themeToggle.addEventListener('change', function(e) {
            if (e.target.checked) {
                document.documentElement.setAttribute('data-theme', 'dark');
                localStorage.setItem('theme', 'dark');
            } else {
                document.documentElement.setAttribute('data-theme', 'light');
                localStorage.setItem('theme', 'light');
            }
        });
    }

    // 2. Show / Hide Password Toggle
    const passwordToggleButtons = document.querySelectorAll('.password-toggle-btn');
    passwordToggleButtons.forEach(button => {
        button.addEventListener('click', function() {
            const inputId = this.getAttribute('data-target');
            const passwordInput = document.getElementById(inputId);
            const icon = this.querySelector('i');
            
            if (passwordInput.type === 'password') {
                passwordInput.type = 'text';
                icon.classList.remove('fa-eye');
                icon.classList.add('fa-eye-slash');
            } else {
                passwordInput.type = 'password';
                icon.classList.remove('fa-eye-slash');
                icon.classList.add('fa-eye');
            }
        });
    });

    // 3. Auto-Dismiss Flash Alerts after 5 seconds
    const alerts = document.querySelectorAll('.alert-dismissible');
    alerts.forEach(alert => {
        setTimeout(() => {
            const bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
            if (bsAlert) bsAlert.close();
        }, 5000);
    });

    // 4. Drag & Drop File Upload Handler
    const dragArea = document.getElementById('drag-area');
    const fileInput = document.getElementById('evidence-file-input');
    const uploadProgressContainer = document.getElementById('upload-progress-container');
    const uploadProgressBar = document.getElementById('upload-progress-bar');
    const previewContainer = document.getElementById('preview-container');

    if (dragArea && fileInput) {
        // Trigger file input click when clicking drag area
        dragArea.addEventListener('click', () => fileInput.click());

        // Highlight drag area on drag activities
        ['dragenter', 'dragover'].forEach(eventName => {
            dragArea.addEventListener(eventName, (e) => {
                e.preventDefault();
                dragArea.classList.add('dragover');
            }, false);
        });

        ['dragleave', 'drop'].forEach(eventName => {
            dragArea.addEventListener(eventName, (e) => {
                e.preventDefault();
                dragArea.classList.remove('dragover');
            }, false);
        });

        // Handle file drop
        dragArea.addEventListener('drop', (e) => {
            const dt = e.dataTransfer;
            const files = dt.files;
            if (files.length > 0) {
                fileInput.files = files;
                handleFileSelection(files[0]);
            }
        });

        // Handle file select via file chooser
        fileInput.addEventListener('change', (e) => {
            if (e.target.files.length > 0) {
                handleFileSelection(e.target.files[0]);
            }
        });
    }

    function handleFileSelection(file) {
        // Clear previous previews
        previewContainer.innerHTML = '';
        if (uploadProgressContainer) {
            uploadProgressContainer.classList.remove('d-none');
            uploadProgressBar.style.width = '0%';
            uploadProgressBar.textContent = '0%';
        }

        // Simulate local processing progress (mock indicator)
        let progress = 0;
        const interval = setInterval(() => {
            progress += 10;
            if (uploadProgressBar) {
                uploadProgressBar.style.width = progress + '%';
                uploadProgressBar.textContent = progress + '%';
            }
            if (progress >= 100) {
                clearInterval(interval);
                setTimeout(() => {
                    if (uploadProgressContainer) uploadProgressContainer.classList.add('d-none');
                    showFilePreview(file);
                }, 300);
            }
        }, 50);
    }

    function showFilePreview(file) {
        const fileType = file.type;
        const fileName = file.name;
        
        const thumbnail = document.createElement('div');
        thumbnail.className = 'preview-thumbnail animate__animated animate__fadeIn';

        const removeBtn = document.createElement('button');
        removeBtn.className = 'remove-btn';
        removeBtn.innerHTML = '<i class="fas fa-times"></i>';
        removeBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            fileInput.value = ''; // Reset input
            thumbnail.remove();
        });
        thumbnail.appendChild(removeBtn);

        // Check if file is image, video or other
        if (fileType.startsWith('image/')) {
            const img = document.createElement('img');
            const reader = new FileReader();
            reader.onload = (e) => img.src = e.target.result;
            reader.readAsDataURL(file);
            thumbnail.appendChild(img);
        } else if (fileType.startsWith('video/')) {
            const videoIcon = document.createElement('div');
            videoIcon.className = 'doc-icon';
            videoIcon.innerHTML = '<i class="fas fa-file-video text-danger"></i>';
            thumbnail.appendChild(videoIcon);
            
            const textLabel = document.createElement('small');
            textLabel.className = 'd-block text-center mt-1 text-truncate px-1';
            textLabel.style.fontSize = '10px';
            textLabel.textContent = fileName;
            thumbnail.appendChild(textLabel);
        } else {
            // General document icon
            const docIcon = document.createElement('div');
            docIcon.className = 'doc-icon';
            let iconMarkup = '<i class="fas fa-file-alt text-primary"></i>';
            if (fileName.endsWith('.pdf')) {
                iconMarkup = '<i class="fas fa-file-pdf text-danger"></i>';
            } else if (fileName.endsWith('.zip') || fileName.endsWith('.rar')) {
                iconMarkup = '<i class="fas fa-file-archive text-warning"></i>';
            } else if (fileName.endsWith('.doc') || fileName.endsWith('.docx')) {
                iconMarkup = '<i class="fas fa-file-word text-info"></i>';
            }
            docIcon.innerHTML = iconMarkup;
            thumbnail.appendChild(docIcon);
        }
        
        previewContainer.appendChild(thumbnail);
    }

    // 5. Client Search for Students Management (CRUD Search)
    const studentSearchInput = document.getElementById('student-search');
    if (studentSearchInput) {
        studentSearchInput.addEventListener('keyup', function() {
            const query = this.value.toLowerCase().trim();
            const rows = document.querySelectorAll('#studentsTable tbody tr');
            
            rows.forEach(row => {
                const name = row.cells[1].textContent.toLowerCase();
                const prn = row.cells[2].textContent.toLowerCase();
                const email = row.cells[3].textContent.toLowerCase();
                const mobile = row.cells[4].textContent.toLowerCase();
                
                if (name.includes(query) || prn.includes(query) || email.includes(query) || mobile.includes(query)) {
                    row.style.display = '';
                } else {
                    row.style.display = 'none';
                }
            });
        });
    }

    // 6. Client Search & Filters for Complaints Management
    const complaintSearchInput = document.getElementById('complaint-search');
    const complaintFilterSelect = document.getElementById('complaint-filter-status');
    
    function filterComplaints() {
        const query = complaintSearchInput ? complaintSearchInput.value.toLowerCase().trim() : '';
        const filterStatus = complaintFilterSelect ? complaintFilterSelect.value : 'all';
        const rows = document.querySelectorAll('#complaintsTable tbody tr');
        
        rows.forEach(row => {
            const complaintId = row.cells[0].textContent.toLowerCase();
            const prn = row.cells[1].textContent.toLowerCase();
            const name = row.cells[2].textContent.toLowerCase();
            const desc = row.cells[3].textContent.toLowerCase();
            const status = row.getAttribute('data-status'); // Set data-status attribute on TR
            
            const matchesQuery = complaintId.includes(query) || prn.includes(query) || name.includes(query) || desc.includes(query);
            const matchesStatus = filterStatus === 'all' || status === filterStatus;
            
            if (matchesQuery && matchesStatus) {
                row.style.display = '';
            } else {
                row.style.display = 'none';
            }
        });
    }

    if (complaintSearchInput) complaintSearchInput.addEventListener('keyup', filterComplaints);
    if (complaintFilterSelect) complaintFilterSelect.addEventListener('change', filterComplaints);

    // 7. Map Edit Student Modal Data
    const editStudentButtons = document.querySelectorAll('.edit-student-btn');
    const editStudentForm = document.getElementById('editStudentForm');
    if (editStudentButtons && editStudentForm) {
        editStudentButtons.forEach(btn => {
            btn.addEventListener('click', function() {
                const studentId = this.getAttribute('data-id');
                const name = this.getAttribute('data-name');
                const prn = this.getAttribute('data-prn');
                const email = this.getAttribute('data-email');
                const mobile = this.getAttribute('data-mobile');
                
                document.getElementById('edit-student-id').value = studentId;
                document.getElementById('edit-student-name').value = name;
                document.getElementById('edit-student-prn').value = prn;
                document.getElementById('edit-student-email').value = email;
                document.getElementById('edit-student-mobile').value = mobile;
                document.getElementById('edit-student-password').value = ''; // Keep password blank unless changing
                
                // Update form action url dynamically
                editStudentForm.action = `/admin/student/${studentId}/update`;
            });
        });
    }

    // 8. Map Update Status Modal Data
    const updateStatusButtons = document.querySelectorAll('.update-status-btn');
    const updateStatusForm = document.getElementById('updateStatusForm');
    if (updateStatusButtons && updateStatusForm) {
        updateStatusButtons.forEach(btn => {
            btn.addEventListener('click', function() {
                const complaintId = this.getAttribute('data-id');
                const currentStatus = this.getAttribute('data-status');
                
                document.getElementById('update-complaint-id').value = complaintId;
                document.getElementById('update-complaint-status').value = currentStatus;
                
                // Update form action url dynamically
                updateStatusForm.action = `/admin/complaint/${complaintId}/status`;
            });
        });
    }

    // 9. Map View Complaint Modal Data
    const viewComplaintButtons = document.querySelectorAll('.view-complaint-btn');
    if (viewComplaintButtons) {
        viewComplaintButtons.forEach(btn => {
            btn.addEventListener('click', function() {
                const id = this.getAttribute('data-id');
                const prn = this.getAttribute('data-prn');
                const name = this.getAttribute('data-name');
                const email = this.getAttribute('data-email') || 'N/A';
                const mobile = this.getAttribute('data-mobile') || 'N/A';
                const title = this.getAttribute('data-title');
                const desc = this.getAttribute('data-description');
                const date = this.getAttribute('data-date');
                const loc = this.getAttribute('data-location') || 'N/A';
                const file = this.getAttribute('data-file');
                const status = this.getAttribute('data-status');
                const anon = this.getAttribute('data-anonymous') === '1';

                document.getElementById('view-cid').textContent = id;
                document.getElementById('view-title').textContent = title;
                document.getElementById('view-desc').textContent = desc;
                document.getElementById('view-date').textContent = date;
                document.getElementById('view-loc').textContent = loc;
                document.getElementById('view-status').textContent = status;

                // Adjust badge color
                const badge = document.getElementById('view-status');
                badge.className = 'badge';
                if (status === 'Submitted') badge.classList.add('badge-submitted');
                else if (status === 'Under Review') badge.classList.add('badge-review');
                else if (status === 'Resolved') badge.classList.add('badge-resolved');

                // Adjust user identification block (check anonymity toggle)
                if (anon) {
                    document.getElementById('view-student-name').textContent = 'Anonymous Report';
                    document.getElementById('view-student-prn').textContent = 'MASKED';
                    document.getElementById('view-student-email').textContent = 'MASKED';
                    document.getElementById('view-student-mobile').textContent = 'MASKED';
                } else {
                    document.getElementById('view-student-name').textContent = name;
                    document.getElementById('view-student-prn').textContent = prn;
                    document.getElementById('view-student-email').textContent = email;
                    document.getElementById('view-student-mobile').textContent = mobile;
                }

                // File Attachment Block
                const fileBlock = document.getElementById('view-file-block');
                if (file && file !== 'None') {
                    fileBlock.classList.remove('d-none');
                    const downloadBtn = document.getElementById('view-file-download');
                    downloadBtn.href = `/static/uploads/${file}`;
                    downloadBtn.setAttribute('download', file);
                    
                    // Simple file visualizer check for images
                    const viewer = document.getElementById('view-file-preview');
                    viewer.innerHTML = '';
                    const lowerFile = file.toLowerCase();
                    if (lowerFile.endsWith('.png') || lowerFile.endsWith('.jpg') || lowerFile.endsWith('.jpeg') || lowerFile.endsWith('.gif')) {
                        const img = document.createElement('img');
                        img.src = `/static/uploads/${file}`;
                        img.className = 'img-fluid rounded mt-2 border border-secondary';
                        img.style.maxHeight = '200px';
                        viewer.appendChild(img);
                    } else if (lowerFile.endsWith('.mp4') || lowerFile.endsWith('.mov') || lowerFile.endsWith('.avi')) {
                        const vid = document.createElement('video');
                        vid.src = `/static/uploads/${file}`;
                        vid.controls = true;
                        vid.className = 'w-100 rounded mt-2 border border-secondary';
                        vid.style.maxHeight = '200px';
                        viewer.appendChild(vid);
                    } else {
                        viewer.innerHTML = `<div class="p-2 border rounded mt-2 bg-light text-dark"><i class="fas fa-file-alt me-2"></i> ${file}</div>`;
                    }
                } else {
                    fileBlock.classList.add('d-none');
                }
            });
        });
    }

    // 10. Direct Routing based on URL Anchor tags for Sidebar
    const hash = window.location.hash;
    if (hash) {
        const link = document.querySelector(`.admin-sidebar-link[href="${hash}"]`);
        if (link) {
            // Trigger tab click or activate link visually
            activateSidebarLink(link);
        }
    }

    const sidebarLinks = document.querySelectorAll('.admin-sidebar-link');
    sidebarLinks.forEach(link => {
        link.addEventListener('click', function(e) {
            if (this.getAttribute('href').startsWith('#')) {
                e.preventDefault();
                activateSidebarLink(this);
                window.location.hash = this.getAttribute('href');
            }
        });
    });

    function activateSidebarLink(activeLink) {
        sidebarLinks.forEach(l => l.classList.remove('active'));
        activeLink.classList.add('active');
        
        // Toggle view containers
        const targetId = activeLink.getAttribute('href').replace('#', '');
        const views = document.querySelectorAll('.admin-view-panel');
        views.forEach(v => v.classList.add('d-none'));
        
        const targetView = document.getElementById(targetId);
        if (targetView) targetView.classList.remove('d-none');
    }
});

// 11. PDF Export Client-Side Builder
function exportToPDF() {
    const { jsPDF } = window.jspdf;
    if (!jsPDF) {
        alert('PDF utility is loading. Please try again in a moment.');
        return;
    }
    
    const doc = new jsPDF('l', 'mm', 'a4'); // Landscape A4 size
    
    // Institutional Header
    doc.setFillColor(0, 51, 102); // SIT Blue
    doc.rect(0, 0, 297, 24, 'F');
    
    doc.setFont('Helvetica', 'bold');
    doc.setFontSize(16);
    doc.setTextColor(255, 255, 255);
    doc.text('SHARAD INSTITUTE OF TECHNOLOGY, ICHALKARANJI', 14, 16);
    
    doc.setFontSize(11);
    doc.setFont('Helvetica', 'normal');
    doc.text('Confidential Anti-Ragging Cell Incidents Log', 14, 32);
    doc.text(`Generated on: ${new Date().toLocaleString()}`, 220, 32);
    
    // Compile Table Data
    const headers = [['ID', 'Student PRN', 'Student Name', 'Incident Title', 'Date', 'Location', 'Status']];
    const data = [];
    const rows = document.querySelectorAll('#complaintsTable tbody tr');
    
    rows.forEach(row => {
        // Skip hidden search rows
        if (row.style.display === 'none') return;
        
        const id = row.cells[0].textContent.trim();
        const prn = row.cells[1].textContent.trim();
        const name = row.cells[2].textContent.trim();
        const title = row.cells[3].querySelector('strong').textContent.trim();
        const date = row.cells[5].textContent.trim();
        const location = row.getAttribute('data-location') || 'N/A';
        const status = row.getAttribute('data-status');
        
        data.push([id, prn, name, title, date, location, status]);
    });
    
    doc.autoTable({
        head: headers,
        body: data,
        startY: 38,
        theme: 'grid',
        headStyles: { fillColor: [0, 51, 102], textColor: [255, 255, 255], fontStyle: 'bold' },
        alternateRowStyles: { fillColor: [245, 247, 250] },
        styles: { fontSize: 9, cellPadding: 3 },
        margin: { top: 38 }
    });
    
    doc.save(`SIT_AntiRagging_Reports_${new Date().toISOString().slice(0,10)}.pdf`);
}

// 12. Local UI Print Trigger
function printReport() {
    window.print();
}
