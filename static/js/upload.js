/* Upload page: drag/drop file picker, auto format detection, and built-in sample loader */
document.addEventListener("DOMContentLoaded", () => {
  const dropzone = document.getElementById("schemaDropzone");
  const fileInput = document.getElementById("schemaFileInput");
  const fileBadge = document.getElementById("selectedFileName");
  const formatSelect = document.getElementById("sourceFormatSelect");
  const textArea = document.getElementById("rawSchemaTextarea");

  if (dropzone && fileInput) {
    dropzone.addEventListener("click", () => fileInput.click());
    dropzone.addEventListener("dragover", (e) => {
      e.preventDefault();
      dropzone.classList.add("drag-over");
    });
    dropzone.addEventListener("dragleave", () => dropzone.classList.remove("drag-over"));
    dropzone.addEventListener("drop", (e) => {
      e.preventDefault();
      dropzone.classList.remove("drag-over");
      if (e.dataTransfer.files.length) {
        fileInput.files = e.dataTransfer.files;
        handleFileSelected(e.dataTransfer.files[0]);
      }
    });
    fileInput.addEventListener("change", () => {
      if (fileInput.files.length) {
        handleFileSelected(fileInput.files[0]);
      }
    });
  }

  function handleFileSelected(file) {
    if (fileBadge) {
      fileBadge.textContent = `${file.name} (${Math.max(1, Math.round(file.size / 1024))} KB)`;
      fileBadge.classList.remove("d-none");
    }
    const ext = (file.name.split(".").pop() || "").toLowerCase();
    if (formatSelect && ["sql", "json", "csv"].includes(ext)) {
      formatSelect.value = ext;
    } else if (formatSelect && ["db", "sqlite", "sqlite3"].includes(ext)) {
      formatSelect.value = "database";
    }
  }

  // Sample snippets for rapid testing
  const samples = {
    sql: {
      format: "sql",
      version: "v1.1-sample",
      content: `CREATE TABLE users (\n  user_id INTEGER PRIMARY KEY,\n  full_name VARCHAR(120) NOT NULL,\n  email VARCHAR(160) UNIQUE NOT NULL\n);\n\nCREATE TABLE invoices (\n  invoice_id INTEGER PRIMARY KEY,\n  user_id INTEGER NOT NULL,\n  amount DECIMAL(10,2) NOT NULL,\n  CONSTRAINT fk_invoices_user FOREIGN KEY (user_id) REFERENCES users(user_id)\n);`,
    },
    json: {
      format: "json",
      version: "v1.1-json",
      content: JSON.stringify(
        {
          schema_name: "billing_v1",
          dialect: "postgres",
          tables: {
            accounts: {
              columns: [
                { name: "account_id", type: "INTEGER", primary_key: true, nullable: false },
                { name: "org_name", type: "VARCHAR(120)", nullable: false },
                { name: "billing_email", type: "VARCHAR(180)", nullable: false, unique: true },
              ],
            },
            subscriptions: {
              columns: [
                { name: "sub_id", type: "INTEGER", primary_key: true, nullable: false },
                { name: "account_id", type: "INTEGER", nullable: false },
                { name: "plan_code", type: "VARCHAR(40)", nullable: false },
              ],
              foreign_keys: [
                {
                  name: "fk_sub_account",
                  columns: ["account_id"],
                  references_table: "accounts",
                  references_columns: ["account_id"],
                },
              ],
            },
          },
        },
        null,
        2
      ),
    },
    csv: {
      format: "csv",
      version: "v1.0-csv-demo",
      content: `table_name,column_name,data_type,is_nullable,is_primary_key,is_unique,default_value,references_table,references_column,constraint_name\nteams,team_id,INTEGER,false,true,true,,,\nteams,team_name,VARCHAR(80),false,false,true,,,\nmembers,member_id,INTEGER,false,true,true,,,\nmembers,team_id,INTEGER,false,false,false,,teams,team_id,fk_members_team\nmembers,email,VARCHAR(150),false,false,true,,,`,
    },
  };

  document.querySelectorAll("[data-sample-kind]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const kind = btn.getAttribute("data-sample-kind");
      const sample = samples[kind];
      if (!sample || !textArea) return;
      textArea.value = sample.content;
      if (formatSelect) formatSelect.value = sample.format;
      const verInput = document.getElementById("versionLabelInput");
      if (verInput && !verInput.value.trim()) verInput.value = sample.version;
    });
  });
});
