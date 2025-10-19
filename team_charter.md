lear# Team Charter Template
Last updated: [ 2025-10-01 ]

## Team Name: JEGA

### Team Members:
- Gustavo Londono
- Joe Staller
- Aaron Guo
- Evelina Naumovich

## 1. Project Summary
Our project, the Academic Testing Facility, is designed for educational establishments and their faculty members. In today's academic landscape, a significant problem is that students often rely on outside resources to complete assignments, which undermines their ability to understand fundamental concepts and truly learn the course material. The Academic Testing Facility addresses this by allowing instructors to configure a secure, isolated testing environment through an intuitive interface, ensuring students are accurately assessed on their own capabilities.

The key differentiator of our product is its unique, preventative approach to academic integrity. Current market solutions are often either overly restrictive lockdown browsers or ineffective proctoring tools. Our system is not a surveillance tool; instead, it is a thoughtfully designed preventative measure combining network isolation, database-backed activity logs, and an easy-to-use interactive Web UI. We are taking a balanced approach to maintain academic integrity while allowing students to complete assignments in their natural working environment. Our innovation lies in developing a user-friendly, all-in-one solution that fills a significant gap in the market. This demand is evident from past instances, such as professors at our own university actively seeking a similar product, only to find no openly available or well-maintained alternatives. By inheriting a working prototype from a professor and developing it into a robust, professional-grade product with a proper interface and backend, we are creating something truly novel and necessary.

This project also addresses a broader societal need by helping to ensure the proper reinforcement of course fundamentals and learning objectives. When students graduate without a genuine understanding of the code and concepts they submitted, they enter the workforce severely unprepared and may face significant challenges in their careers. Our facility aims to foster a more authentic learning environment, better preparing students for future success.

## 2. Project Objectives
The Academic Testing Facility is a secure lab testing environment that provides instructors an easy and reliable method to assess their students’ capabilities without access to prohibited resources. Our team is developing a solution that addresses significant technical complexity through three main components: a user-friendly Web UI for instructors to manage users and distribute files; a complex networking and server infrastructure using DNS and firewalls to isolate the testing environment; and robust database integration for logging student activity, session overviews, and suspicious behaviors for analytical review.

### 2.1 Specific Goals
- **Secure Assessments:** Create a secure, isolated network using firewall rules and DNS manipulation to prevent students from using prohibited external resources during exams and assignments.
- **Provide Insight:** Give instructors detailed logs and real-time analytics on student activity within the lab environment for review and assessment.
- **Intuitive User Interface:** Build a user-friendly web interface for instructors to easily manage users, files, and lab sessions without needing advanced technical knowledge.
- **Alert System:** Implement a cheating-detection mechanism to alert test proctors of any suspicious student behavior in real-time.
- **Seamless And Robust Integration:** Develop a framework that allows future educational establishments to install our testing facility into their own lab environments simply and quickly.

## 3. Roles and Responsibilities

### 3.1 Team Lead
The team lead, Evelina Naumovich, is responsible for managing team deadlines and keeping everyone on track. Their concrete responsibilities include:
- reminding team members to post weekly status updates
- take notes during meetings and share in slack channel
- schedule time for team to sync

### 3.2 Member Roles
| Member Name       | Strengths                                                | Technical Responsibilities                                                                         |
| ----------------- | -------------------------------------------------------- | -------------------------------------------------------------------------------------------------- |
| Aaron Guo         | Python, UI/UX, CSS, HTML, React, Databases, Flask        | Understanding/Developing Backend, Creation/Development of the UI/UX, Backend-Frontend Integration. |
| Evelina Naumovich | UI/UX, ml, backend, databases                            | Frontend, Backend                                                                                  |
| Gustavo Londono   | Networking, security, databases, webservers, backend     | Backend, Networking, Security, Frontend                                                            |
| Joe Staller       | Security, Networking, ML / DL, Databases, Backend, React | Networking, Security, Backend                                                                      |

### 3.3 Logistics
- **Gustavo Londono** : Liaison between the team and client. Reports current status updates from weekly standup meetings.
- **Evelina Naumovich** : Responsible for taking notes during instructor meetings and posting them to slack.
- **Aaron Guo** : Responsible for creating tickets regarding the frontend to backend integration and frontend/backend development.
- **Joe Staller** : Responsible for creating weekly status update tickets and moving them to done as the sprint progresses.

## 4. Communication Guidelines

### 4.1 Communication Tools
- We will use slack for async communication between team members, mentors, and instructors
- We will use Zoom for weekly meetings with instructors and mentors
- We will use github projects to track sprint progress and post weekly updates

### 4.2 Meetings
- Weekly meetings with the team mentor will be held **Wednesday 8pm** over Zoom.
- Weekly meetings with the instructor will be held **Tuesday 9am** over Zoom.
- The team will meet for a general touchbase on **Mondays at 8:30pm**. This meeting will be in a hybrid format (In-Person/Zoom).

### 4.3 Documentation & Reporting
- Meeting notes will be documented and shared over Slack within 24 hours of each meeting.
- Team members will post weekly status updates to github projects no later than **Wednesday** night outlining:
	- what they worked on over the past week
	- if they are blocked on anything
	- what they are currently working on
- All members will be given equal opportunity to participate in discussion and be open to listening to diverse perspectives on all topics/ideas.
- All members must be transparent about their progress, challenges, and any delays they anticipate.

## 5. Decision-Making Process
- **Consensus-Based Decisions**: Major decisions will be made through consensus among all team members. In case of a deadlock, a majority vote will have the final say. If no majority is reached, the team will reach out to our mentor (Austin).
- **Documentation**: All decisions must be documented and shared with the team to ensure clarity and alignment.
- **Conflict Resolution**: Any conflicts between team members should first be addressed internally through open communication. If unresolved, members must notify the instructor who will then mediate.

## 6. Performance Standards

### 6.1 Work Distribution
- **Flexibility**: If a member is unable to complete a task, they must notify the team as soon as possible to allow for reallocation or assistance.

### 6.2 Respect and Professionalism
- **Mutual Respect**: All members are expected to treat each other with respect and professionalism.
- **Constructive Feedback**: Feedback should be given and received constructively, focusing on improving the project.

## 7. Resource Allocation
- **Time Commitment**: All members are expected to spend ~10 hours of time outside of class per week on the project.
- **Workload Distribution**: Tasks will be assigned based on each member's expertise and availability. Each member is expected to complete their assigned tasks within the agreed-upon deadlines. 
- **Shared Resources:** 
    - Shared Development Server
    - Github Repo/Project Board
    - Shared GW Owned Laptops

## 8. AI Use
We will use GitHub CoPilot and ChatGPT to assist in development. To maintain code quality, we will ensure unit test coverage >= 80%. If an AI tool was used to generate code, this will be noted in the PR description or as a comment on specific lines of code to help with PR review.

## 9. Signatures
By signing below, each team member agrees to uphold this team charter (add names as separate commits):
- Gustavo Londono, 10-01-2025
- [Joe Staller], [10-01-2025]
- Aaron Guo , 10-01-2025
- [Evelina Naumovich] , [10-01-2025]

## 10. Charter Review and Updates
This charter was last updated on [2025-10-01].
