import type { Profile } from "../../domain/types";

export interface FormValues {
  studentStatus: string;
  age: string;
  citizenship: string;
  incomeBracket: string;
  gradeScore: string;
  housing: string;
  ownsHome: string;
  participatingRegion: string;
  query: string;
}

export const INITIAL_FORM_VALUES: FormValues = {
  studentStatus: "",
  age: "",
  citizenship: "",
  incomeBracket: "unknown",
  gradeScore: "",
  housing: "",
  ownsHome: "unknown",
  participatingRegion: "unknown",
  query: ""
};

export const DEMO_FORM_VALUES: FormValues = {
  studentStatus: "enrolled",
  age: "23",
  citizenship: "KR",
  incomeBracket: "4",
  gradeScore: "88",
  housing: "separateRent",
  ownsHome: "false",
  participatingRegion: "true",
  query: "통학 교통비와 생활비 부담을 줄이고 싶어요"
};

function numberOrUnknown(value: string): number | "unknown" {
  return value === "" || value === "unknown" ? "unknown" : Number(value);
}

function booleanOrUnknown(value: string): boolean | "unknown" {
  if (value === "true") return true;
  if (value === "false") return false;
  return "unknown";
}

export function toProfile(values: FormValues): Profile {
  return {
    studentStatus: values.studentStatus,
    age: Number(values.age),
    citizenship: values.citizenship,
    incomeBracket: numberOrUnknown(values.incomeBracket),
    gradeScore: numberOrUnknown(values.gradeScore),
    housing: values.housing || "unknown",
    ownsHome: booleanOrUnknown(values.ownsHome),
    participatingRegion: booleanOrUnknown(values.participatingRegion)
  };
}
