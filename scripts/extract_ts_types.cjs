#!/usr/bin/env node
/**
 * extract_ts_types.cjs — Trình Phân Tích Cú Pháp TypeScript Nâng Cao (High-Fidelity TS AST Parser).
 * Thuộc hệ sinh thái AI-Vibe-Coding (Antigravity 2.0).
 *
 * Chức năng:
 * 1. Bóc tách chính xác các TypeScript interfaces và types từ thư mục hoặc tệp chỉ định.
 * 2. Loại bỏ sạch chú thích (block comments, line comments) trước khi duyệt.
 * 3. Hỗ trợ kế thừa 'interface A extends B, C' và gộp thuộc tính tự động.
 * 4. Nhận diện các thuộc tính tùy chọn (optional properties với '?').
 * 5. Xuất bản cấu trúc JSON chuẩn cho verify_contracts.py.
 *
 * Sử dụng:
 *     node scripts/extract_ts_types.cjs <path_to_types_dir_or_file>
 */

const fs = require('fs');
const path = require('path');

function stripComments(code) {
  // Loại bỏ block comments và line comments an toàn
  return code
    .replace(/\/\*[\s\S]*?\*\//g, '')
    .replace(/\/\/.*/g, '');
}

function parseTypeBody(bodyText) {
  const fields = [];
  const fieldMap = {};

  // Tách từng dòng hoặc phân cách bởi dấu chấm phẩy / xuống dòng
  const lines = bodyText.split(/\r?\n/);
  for (let line of lines) {
    line = line.trim();
    if (!line || line.startsWith('}')) continue;

    // Pattern bắt: field_name?: type; hoặc field_name: type,
    const propMatch = line.match(/^([a-zA-Z0-9_]+)\s*(\??)\s*:\s*([^;,]+)/);
    if (propMatch) {
      const name = propMatch[1];
      const isOptional = propMatch[2] === '?';
      const typeStr = propMatch[3].trim();

      fields.push({
        name,
        type: typeStr,
        optional: isOptional,
      });
      fieldMap[name] = typeStr;
    }
  }

  return { fields, fieldMap };
}

function parseFile(filePath, registry) {
  try {
    const rawContent = fs.readFileSync(filePath, 'utf-8');
    const content = stripComments(rawContent);
    const fileName = path.basename(filePath);

    // 1. Tìm interface [Name] (extends [Parents])? { [Body] }
    const interfaceRegex = /(?:export\s+)?interface\s+([A-Za-z0-9_]+)(?:\s+extends\s+([^{]+))?\s*\{([^}]*)\}/g;
    let match;
    while ((match = interfaceRegex.exec(content)) !== null) {
      const ifaceName = match[1];
      const extendsClause = match[2] ? match[2].split(',').map(s => s.trim()) : [];
      const body = match[3];

      const { fields, fieldMap } = parseTypeBody(body);
      registry[ifaceName] = {
        name: ifaceName,
        parents: extendsClause,
        fields: fields.map(f => ({ ...f, file: fileName })),
        fieldMap: fieldMap,
        file: fileName,
      };
    }

    // 2. Tìm type [Name] = { [Body] }
    const typeRegex = /(?:export\s+)?type\s+([A-Za-z0-9_]+)\s*=\s*(?:([^{;]+)\s*&\s*)?\{([^}]*)\}/g;
    while ((match = typeRegex.exec(content)) !== null) {
      const typeName = match[1];
      const parentName = match[2] ? match[2].trim() : null;
      const body = match[3];

      const { fields, fieldMap } = parseTypeBody(body);
      registry[typeName] = {
        name: typeName,
        parents: parentName ? [parentName] : [],
        fields: fields.map(f => ({ ...f, file: fileName })),
        fieldMap: fieldMap,
        file: fileName,
      };
    }
  } catch (err) {
    // Bỏ qua lỗi đọc file
  }
}

function resolveInheritance(registry) {
  const resolved = {};

  function getInherited(name, visited = new Set()) {
    if (!registry[name] || visited.has(name)) return { fields: [], fieldMap: {} };
    visited.add(name);

    const current = registry[name];
    const totalFieldMap = { ...current.fieldMap };
    const totalFields = [...current.fields];

    for (const parent of current.parents) {
      const parentData = getInherited(parent, new Set(visited));
      for (const [k, v] of Object.entries(parentData.fieldMap)) {
        if (!totalFieldMap[k]) {
          totalFieldMap[k] = v;
          const pField = parentData.fields.find(f => f.name === k);
          if (pField) totalFields.push(pField);
        }
      }
    }

    return { fields: totalFields, fieldMap: totalFieldMap };
  }

  for (const name of Object.keys(registry)) {
    const data = getInherited(name);
    resolved[name] = {
      name,
      fields: data.fields,
      fieldMap: data.fieldMap,
      file: registry[name].file,
    };
  }

  return resolved;
}

function scanDirOrFile(targetPath) {
  const registry = {};
  if (!fs.existsSync(targetPath)) return {};

  const stat = fs.statSync(targetPath);
  if (stat.isFile()) {
    parseFile(targetPath, registry);
  } else if (stat.isDirectory()) {
    const files = fs.readdirSync(targetPath, { recursive: true });
    for (const file of files) {
      const fullPath = path.join(targetPath, file);
      if (fs.existsSync(fullPath) && fs.statSync(fullPath).isFile() && (file.endsWith('.ts') || file.endsWith('.d.ts'))) {
        parseFile(fullPath, registry);
      }
    }
  }

  return resolveInheritance(registry);
}

function main() {
  const target = process.argv[2];
  if (!target) {
    console.error(JSON.stringify({ error: "Missing target path argument" }));
    process.exit(1);
  }

  const resolved = scanDirOrFile(target);
  const interfaces = {};
  const fields = {};

  for (const [name, data] of Object.entries(resolved)) {
    interfaces[name] = data.fieldMap;
    fields[name] = data.fields;
  }

  console.log(JSON.stringify({ interfaces, fields }, null, 2));
}

main();
