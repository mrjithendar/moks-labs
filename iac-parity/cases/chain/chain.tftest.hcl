run "plan_only" {
  command = plan
  assert {
    condition     = terraform_data.second.input == "made-up-2"
    error_message = "The second resource should be named after the first."
  }
}

run "apply" {
  variables {
    size = 3
  }
  assert {
    condition     = output.name == "made-up-3"
    error_message = "The output should follow the size."
  }
}

run "refuses_zero" {
  command = plan
  variables {
    size = 0
  }
  expect_failures = [var.size]
}
