const fs = require("node:fs")
const Ajv = require("ajv")
const ajv = new Ajv({strict:false, allErrors:true, validateFormats:false})
const schema = require("../../hs_cloudnative_schemas/schema/json_schemas/resource_edit_schema.json")
const validate = ajv.compile(schema)
if (!validate(JSON.parse(fs.readFileSync(0, "utf8")))) {
  console.error(validate.errors.slice(0,3).map(e=>[e.instancePath,e.message]))
  process.exitCode = 1
}
