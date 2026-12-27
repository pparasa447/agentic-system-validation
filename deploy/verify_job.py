import unittest
from kubernetes_validate import validate
from render import render


class JobContract(unittest.TestCase):
    def test_schema(self):
        image = "example.invalid/lab@sha256:" + "a"*64
        job = render(image)
        validate(job, "1.34.0", strict=True)
        spec = job["spec"]["template"]["spec"]
        self.assertFalse(spec["automountServiceAccountToken"])
        self.assertTrue(spec["securityContext"]["runAsNonRoot"])
        task = spec["containers"][0]
        self.assertEqual(task["image"], image)
        self.assertTrue(task["securityContext"]["readOnlyRootFilesystem"])
        self.assertEqual(task["securityContext"]["capabilities"]["drop"], ["ALL"])

    def test_invalid_reference(self):
        for image in ("", "img\nextra", "img@sha256:abc"):
            with self.assertRaises(ValueError):
                render(image)


if __name__ == "__main__":
    unittest.main()
