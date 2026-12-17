    // Keep the original in place until the entire replacement has closed.
    // FAT rename cannot portably replace an existing destination.
    char target[255], staging[260], backup[260];
    int length = snprintf(target, sizeof(target), "%s/%s",
        use_data_dir ? "data/pocketphysics/sketches" : "pocketphysics/sketches", filename);
    if(length < 0 || size_t(length) >= sizeof(target)) return false;
    snprintf(staging, sizeof(staging), "%s.tmp", target);
    snprintf(backup, sizeof(backup), "%s.bak", target);
    struct stat info;
    // Leave interrupted saves available for recovery, including any backup.
    if(stat(backup, &info) == 0 || errno != ENOENT) return false;
    bool exists = stat(target, &info) == 0;
    if(exists ? !S_ISREG(info.st_mode) : errno != ENOENT) return false;
    FILE *file = fopen(staging, "wx");
    if(!file) return false;
    bool written = doc.SaveFile(file);
    if(fclose(file) != 0) written = false;
    if(!written || (exists && rename(target, backup) != 0))
    {
        ::remove(staging);
        return false;
    }
    if(rename(staging, target) != 0)
    {
        if(exists) rename(backup, target);
        ::remove(staging);
        return false;
    }
    if(exists && ::remove(backup) != 0) return false;
    return true;
