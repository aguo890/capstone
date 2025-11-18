import React, { useState, useMemo, useEffect} from 'react';
import './SubmittedFilesPage.css';


interface RosterStudent {
    user_id: number;
    email: string
    first_name: string;
    last_name: string;
    lab_id: string;
}



interface FileSubmission {
    id: number;
    original_filename: string;
    stored_filename: string;
    file_size: number;
    upload_timestamp: string;
    user_id: number;
    student_email: string;
}

const API_BASE_URL = 'http://localhost:8000';

// Helper function to format file sizes
const formatBytes = (bytes: number, decimals = 2) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const dm = decimals < 0 ? 0 : decimals;
    const sizes = ['Bytes', 'KB', 'MB', 'GB', 'TB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(dm)) + ' ' + sizes[i];
};

export const SubmittedFilesPage = () => {
    // In a real application, these two states would be populated by API calls
    console.log('SubmittedFilesPage component is rendering!');
    const [students, setStudents] = useState<RosterStudent[]>([]);
    const [files, setFiles] = useState<FileSubmission[]>([]);
    const [isDropdownOpen, setDropdownOpen] = useState(false);



    // get student and student files 
    useEffect(() => {
        console.log('Attempting to fetch student data...');
        fetch(`${API_BASE_URL}/api/students`)
            .then(res => {
            console.log('Response status:', res.status);
            if (!res.ok) {
                throw new Error(`HTTP error! status: ${res.status}`);
            }
            return res.text();
             })
            .then(text => {
            console.log('Raw response:', text);
            try {
                const data = JSON.parse(text);
                console.log('Students fetched:', data);
                setStudents(data);
            } catch (e) {
                console.error('JSON parse error:', e);
                console.error('Response text was:', text);
            }
            })
            .catch(() => {
                setStudents([]);
            });
        fetch(`${API_BASE_URL}/api/files/student`)
            .then(res => res.json())
            .then(data => setFiles(data))
            .catch(() => setFiles([]));
    }, []);


    // roster and submissions
    const submissionData = useMemo(() => {
        return students.map(student => {
            const submission = files.find(file => file.user_id === student.user_id);
            return {
                ...student,
                file_id: submission?.id || null,
                original_filename: submission?.original_filename || null,
                file_size: submission?.file_size ?? null,
                upload_timestamp: submission?.upload_timestamp || null
            };
        });
    }, [students, files]);



    return (
        <div className="content-card submitted-files-page">

            <div className="toolbar">
                <div className="search-container">
                    {/* --- CHANGED ICON CLASS HERE --- */}
                    <i className="icon fa-solid fa-magnifying-glass"></i>
                    <input type="search" placeholder="Search by student, file name, or GWID..." />
                </div>
                <div className="page-actions">
                    <button className="btn btn-secondary">
                        {/* --- CHANGED ICON CLASS HERE --- */}
                        <i className="icon fa-solid fa-download"></i> Download All (.zip)
                    </button>
                    <div className="dropdown-container">
                        <button className="btn btn-primary" onClick={() => setDropdownOpen(!isDropdownOpen)}>
                            Export
                            {/* --- CHANGED ICON CLASS HERE --- */}
                            <i className={`icon fa-solid fa-caret-down ${isDropdownOpen ? 'open' : ''}`}></i>
                        </button>
                        {isDropdownOpen && (
                            <ul className="dropdown-menu">
                                <li>Export as .CSV</li>
                                <li>Export as Excel</li>
                                <li>Export as .XML</li>
                            </ul>
                        )}
                    </div>
                </div>
            </div>

           <div className="table-container">
                <table>
                    <thead>
                        <tr>
                            <th className="sortable">Student <i className="icon ph-sort-ascending"></i></th>
                            <th className="sortable">GWID <i className="icon ph-sort-ascending"></i></th>
                            <th className="sortable">Email <i className="icon ph-sort-ascending"></i></th>
                            <th className="sortable">File Name <i className="icon ph-sort-ascending"></i></th>
                            <th className="sortable">Size <i className="icon ph-sort-ascending"></i></th>
                            <th className="sortable">Uploaded On <i className="icon ph-sort-ascending"></i></th>
                            <th>Actions</th>
                        </tr>
                    </thead>
                    <tbody>
                        {submissionData.map((row) => (
                            <tr key={row.user_id}>
                                <td>{row.first_name} {row.last_name}</td> 
                                <td>{row.user_id}</td>
                                <td>{row.email}</td>
                                <td>{row.original_filename || <span className="no-submission">No Submission</span>}</td>
                                <td>{row.file_size !== null ? formatBytes(row.file_size) : null}</td>
                                <td>{row.upload_timestamp ? new Date(row.upload_timestamp).toLocaleString() : null}</td>
                                <td>
                                    {row.file_id && (
                                        <a href={`/api/downloads/student/${row.original_filename}`} target="_blank" rel="noopener noreferrer">Download</a>
                                    )}
                                </td>
                            </tr>
                        ))}
                    </tbody>
                </table>
            </div>
        </div>
    );
};



// import React, { useState, useMemo, useEffect} from 'react';
// import './SubmittedFilesPage.css';



// // ======================== DATA MODELS TO MIMIC THE DATABASE ========================



// // Represents a student in the `students` table roster
// interface EnrolledStudent {
//     gwid: string;
//     student_name: string;
//     student_email: string;
//     computer_name: string;
// }



// // Represents a file in the `shared_files` table, with a link to a student
// interface FileSubmission {
//     file_id: number;
//     student_gwid: string; // The "foreign key" linking this file to a student's GWID
//     original_filename: string;
//     file_size: number;
//     upload_timestamp: string;
// }



// // ======================== MOCK DATABASE DATA ========================



// // The complete list of all students enrolled in the course.
// const MOCK_STUDENTS: EnrolledStudent[] = [
//     { gwid: 'G12345678', student_name: 'Alice Smith', student_email: 'asmith@gwu.edu', computer_name: 'LAB-PC-01' },
//     { gwid: 'G87654321', student_name: 'Bob Jones', student_email: 'bjones@gwu.edu', computer_name: 'LAB-PC-02' },
//     { gwid: 'G11223344', student_name: 'Carol Taylor', student_email: 'ctaylor@gwu.edu', computer_name: 'LAB-PC-03' },
//     { gwid: 'G99887766', student_name: 'Diana Miller', student_email: 'dmiller@gwu.edu', computer_name: 'LAB-PC-04' },
//     { gwid: 'G55566777', student_name: 'Ethan Jones', student_email: 'ejones@gwu.edu', computer_name: 'LAB-PC-05' },
// ];



// // The list of files that have been submitted. Note that Ethan (G55566777) has no entry.
// const MOCK_FILES: FileSubmission[] = [
//     { file_id: 1, student_gwid: 'G12345678', original_filename: 'Final_Essay_Draft.docx', file_size: 1845230, upload_timestamp: '2025-10-26T10:30:00Z' },
//     { file_id: 2, student_gwid: 'G87654321', original_filename: 'Project_Code.zip', file_size: 5242880, upload_timestamp: '2025-10-25T15:12:00Z' },
//     { file_id: 3, student_gwid: 'G11223344', original_filename: 'Midterm_Presentation.pptx', file_size: 12582912, upload_timestamp: '2025-10-25T09:45:00Z' },
//     { file_id: 4, student_gwid: 'G99887766', original_filename: 'Lab_Report_4.pdf', file_size: 450560, upload_timestamp: '2025-10-24T22:18:00Z' },
// ];




// // Helper function to format file sizes
// const formatBytes = (bytes: number, decimals = 2) => {
//     if (bytes === 0) return '0 Bytes';
//     const k = 1024;
//     const dm = decimals < 0 ? 0 : decimals;
//     const sizes = ['Bytes', 'KB', 'MB', 'GB', 'TB'];
//     const i = Math.floor(Math.log(bytes) / Math.log(k));
//     return parseFloat((bytes / Math.pow(k, i)).toFixed(dm)) + ' ' + sizes[i];
// };



// export const SubmittedFilesPage = () => {
//     // In a real application, these two states would be populated by API calls
//     const [students] = useState<EnrolledStudent[]>(MOCK_STUDENTS);
//     const [files] = useState<FileSubmission[]>(MOCK_FILES);
//     const [isDropdownOpen, setDropdownOpen] = useState(false);



//     // This logic combines the student roster with their submission status.
//     // It iterates over every student and finds their corresponding file submission, if it exists.
//     const submissionData = useMemo(() => {
//         return students.map(student => {
//             const submission = files.find(file => file.student_gwid === student.gwid);
//             return {
//                 ...student, // Base student info (name, gwid, email, computer)
//                 // Add file info if found, otherwise the values will be null
//                 file_id: submission?.file_id || null,
//                 original_filename: submission?.original_filename || null,
//                 file_size: submission?.file_size ?? null,
//                 upload_timestamp: submission?.upload_timestamp || null
//             };
//         });
//     }, [students, files]);



//     return (
//         <div className="content-card submitted-files-page">



//             <div className="toolbar">
//                 <div className="search-container">
//                     {/* --- CHANGED ICON CLASS HERE --- */}
//                     <i className="icon fa-solid fa-magnifying-glass"></i>
//                     <input type="search" placeholder="Search by student, file name, or GWID..." />
//                 </div>
//                 <div className="page-actions">
//                     <button className="btn btn-secondary">
//                         {/* --- CHANGED ICON CLASS HERE --- */}
//                         <i className="icon fa-solid fa-download"></i> Download All (.zip)
//                     </button>
//                     <div className="dropdown-container">
//                         <button className="btn btn-primary" onClick={() => setDropdownOpen(!isDropdownOpen)}>
//                             Export
//                             {/* --- CHANGED ICON CLASS HERE --- */}
//                             <i className={`icon fa-solid fa-caret-down ${isDropdownOpen ? 'open' : ''}`}></i>
//                         </button>
//                         {isDropdownOpen && (
//                             <ul className="dropdown-menu">
//                                 <li>Export as .CSV</li>
//                                 <li>Export as Excel</li>
//                                 <li>Export as .XML</li>
//                             </ul>
//                         )}
//                     </div>
//                 </div>
//             </div>



//             <div className="table-container">
//                 <table>
//                     <thead>
//                         <tr>
//                             <th className="sortable">Student <i className="icon ph-sort-ascending"></i></th>
//                             <th className="sortable">GWID <i className="icon ph-sort-ascending"></i></th>
//                             <th className="sortable">Email <i className="icon ph-sort-ascending"></i></th>
//                             <th className="sortable">Computer <i className="icon ph-sort-ascending"></i></th>
//                             <th className="sortable">File Name <i className="icon ph-sort-ascending"></i></th>
//                             <th className="sortable">Size <i className="icon ph-sort-ascending"></i></th>
//                             <th className="sortable">Uploaded On <i className="icon ph-sort-ascending"></i></th>
//                             <th>Actions</th>
//                         </tr>
//                     </thead>
//                     <tbody>
//                         {submissionData.map((row) => (
//                             <tr key={row.gwid}>
//                                 <td>{row.student_name}</td>
//                                 <td>{row.gwid}</td>
//                                 <td>{row.student_email}</td>
//                                 <td>{row.computer_name}</td>
//                                 <td>{row.original_filename || <span className="no-submission">No Submission</span>}</td>
//                                 <td>{row.file_size !== null ? formatBytes(row.file_size) : null}</td>
//                                 <td>{row.upload_timestamp ? new Date(row.upload_timestamp).toLocaleString() : null}</td>
//                                 <td>
//                                     {row.file_id && (
//                                         <a href="#" className="action-link" target="_blank" rel="noopener noreferrer">
//                                             Download
//                                         </a>
//                                     )}
//                                 </td>
//                             </tr>
//                         ))}
//                     </tbody>
//                 </table>
//             </div>
//         </div>
//     );
// };