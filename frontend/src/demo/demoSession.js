/**
 * A sample plan for the public demo build.
 *
 * The generator itself cannot run on free hosting: a single planning
 * pass took over two minutes in real use, free tiers cut requests off
 * well before that, and the verification step installs packages and
 * executes generated code - which is not something to expose on a
 * shared server without a sandbox.
 *
 * So the demo shows the review step with a fixed plan instead. It is the
 * real shape the agents produce, and the interface renders it exactly as
 * it renders live output, but the content here is written by hand rather
 * than generated. The UI labels it as a sample wherever it appears -
 * a demo that quietly passes fixed data off as live output is a lie
 * about the product, and buyers and interviewers will find out.
 */

export const DEMO_SESSION = {
  id: "demo",
  idea: "University system with students, instructors, courses and enrollments",

  project: {
    name: "University Management System",
    description:
      "Manages students, instructors, courses and enrollments, with grades recorded per enrollment.",
    framework: "django",
  },

  plan: {
    modules: [
      { name: "students", description: "Student records and enrolment status" },
      { name: "instructors", description: "Teaching staff and their departments" },
      { name: "departments", description: "Academic departments" },
      { name: "courses", description: "Course catalogue" },
      { name: "enrollments", description: "Which student is taking which course" },
      { name: "grades", description: "Marks recorded against an enrollment" },
    ],
    milestones: [
      { name: "Data model", description: "Entities, fields and relationships" },
      { name: "API layer", description: "Authenticated REST endpoints per module" },
      { name: "Frontend", description: "One screen per module" },
    ],
    tasks: [],
  },

  architecture: {
    database: { name: "university_db", engine: "postgresql", tables: [] },
    entities: [
      {
        name: "student",
        module: "students",
        description: "A person enrolled at the university.",
        fields: [
          { name: "full_name", type: "string", required: true, max_length: 150 },
          { name: "national_id", type: "string", required: true, unique: true, max_length: 20 },
          { name: "email", type: "email", required: true, unique: true },
          { name: "date_of_birth", type: "date", required: true },
          { name: "enrollment_date", type: "date", required: true },
          {
            name: "status",
            type: "choice",
            required: true,
            choices: ["active", "suspended", "graduated"],
          },
          { name: "department", type: "foreignkey", required: true, related_entity: "department" },
        ],
        business_rules: [
          "A national ID may only appear once.",
          "A graduated student cannot enrol in new courses.",
        ],
      },
      {
        name: "instructor",
        module: "instructors",
        description: "A member of teaching staff.",
        fields: [
          { name: "full_name", type: "string", required: true, max_length: 150 },
          { name: "email", type: "email", required: true, unique: true },
          { name: "title", type: "choice", required: true, choices: ["lecturer", "professor"] },
          { name: "department", type: "foreignkey", required: true, related_entity: "department" },
        ],
        business_rules: [],
      },
      {
        name: "department",
        module: "departments",
        description: "An academic department.",
        fields: [
          { name: "name", type: "string", required: true, unique: true, max_length: 120 },
          { name: "code", type: "string", required: true, unique: true, max_length: 10 },
        ],
        business_rules: [],
      },
      {
        name: "course",
        module: "courses",
        description: "A course offered by a department.",
        fields: [
          { name: "title", type: "string", required: true, max_length: 200 },
          { name: "code", type: "string", required: true, unique: true, max_length: 12 },
          { name: "credit_hours", type: "integer", required: true },
          { name: "department", type: "foreignkey", required: true, related_entity: "department" },
          { name: "instructor", type: "foreignkey", required: false, related_entity: "instructor" },
        ],
        business_rules: ["Credit hours must be between 1 and 6."],
      },
      {
        name: "enrollment",
        module: "enrollments",
        description: "Links a student to a course for a given term.",
        fields: [
          { name: "student", type: "foreignkey", required: true, related_entity: "student" },
          { name: "course", type: "foreignkey", required: true, related_entity: "course" },
          { name: "term", type: "string", required: true, max_length: 20 },
          { name: "enrolled_on", type: "date", required: true },
        ],
        business_rules: ["A student cannot enrol in the same course twice in one term."],
      },
      {
        name: "grade",
        module: "grades",
        description: "A mark recorded against an enrollment.",
        fields: [
          { name: "enrollment", type: "foreignkey", required: true, related_entity: "enrollment" },
          { name: "score", type: "decimal", required: true },
          { name: "letter", type: "choice", required: false, choices: ["A", "B", "C", "D", "F"] },
          { name: "recorded_on", type: "datetime", required: true },
        ],
        business_rules: ["A score must be between 0 and 100."],
      },
    ],
    relationships: [
      { source: "department", target: "student", type: "OneToMany", description: "Students belong to a department." },
      { source: "department", target: "course", type: "OneToMany", description: "Courses are owned by a department." },
      { source: "instructor", target: "course", type: "OneToMany", description: "An instructor may teach several courses." },
      { source: "student", target: "enrollment", type: "OneToMany", description: "A student may hold many enrollments." },
      { source: "course", target: "enrollment", type: "OneToMany", description: "A course may have many enrolled students." },
      { source: "enrollment", target: "grade", type: "OneToOne", description: "Each enrollment carries one final grade." },
    ],
    services: [],
  },

  file_map: [
    ...["students", "instructors", "departments", "courses", "enrollments", "grades"].flatMap(
      (module) => [
        { path: `backend/${module}/models.py`, generator: "django.model", module, language: "python", description: `${module} models` },
        { path: `backend/${module}/serializers.py`, generator: "django.serializer", module, language: "python", description: `${module} serializers` },
        { path: `backend/${module}/views.py`, generator: "django.view", module, language: "python", description: `${module} views` },
        { path: `backend/${module}/urls.py`, generator: "django.urls", module, language: "python", description: `${module} routes` },
        {
          path: `frontend/src/pages/${module.charAt(0).toUpperCase() + module.slice(1)}Page.jsx`,
          generator: "react.page",
          module,
          language: "javascript",
          description: `${module} screen`,
        },
      ]
    ),
  ],

  status: "awaiting_approval",
};

/** True when this build is the public, backend-free demo. */
export const IS_DEMO = import.meta.env.VITE_DEMO_MODE === "true";
